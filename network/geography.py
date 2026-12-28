# SPDX-License-Identifier: Apache-2.0
"""Balanced panels. Hold both station labels aside before ranking them."""
from pathlib import Path
import sys
import itertools
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from source import dump,locations,rainfall,verify

YEARS={'pilot':(2009,2010,2011),'later':(2012,2013,2014,2015),'roster':(2016,)}
MODELS=(('idw4',4,2),('nearest',1,0),('mean4',4,0),('idw8',8,2),('matched',None,0))
TOL=1e-9


def distances(coords):
    lat,lon=np.radians(coords).T
    a=np.sin((lat[:,None]-lat)/2)**2+np.outer(np.cos(lat),np.cos(lat))*np.sin((lon[:,None]-lon)/2)**2
    d=12742*np.arcsin(np.sqrt(np.clip(a,0,1)))
    assert (np.triu(d,1)[np.triu_indices(len(d),1)]>0).all()
    return d


def donors(D,pairs,k,power):
    P=len(pairs)
    n=len(D)
    up=np.arange(P)[:,None]
    result={}
    for mode in ('separate','joint'):
        distance=D[pairs].copy()
        for a in (0,1):
            distance[up[:,0],a,pairs[:,a]]=np.inf
            if mode=='joint':
                distance[up[:,0],a,pairs[:,1-a]]=np.inf
        index=np.argsort(distance,axis=2,kind='stable')[:,:,:k]
        selected=np.take_along_axis(distance,index,axis=2)
        assert np.all(np.isfinite(selected))
        assert np.all(selected>0)
        weights=selected**(-power)
        result[mode]=(index,weights/weights.sum(2,keepdims=True))
    a=result['separate'][0]
    b=result['joint'][0]
    exposed=(a==pairs[:,::-1,None]).any(2)
    assert np.array_equal(exposed,np.any(a!=b,axis=2)) and not np.any(b==pairs[:,::-1,None])
    return result,exposed.sum(1)


def metrics(pred,target):
    dy=target[:,0]-target[:,1]
    dp=pred[:,0]-pred[:,1]
    decision=np.where(abs(dp)<=TOL,0,np.sign(dp))
    score=decision*np.sign(dy)
    error=np.mean(abs(pred-target),axis=1)
    return np.stack((error,(score>0).astype(float),(score<0).astype(float),
                     ((score==0)&(dy!=0)).astype(float),abs(dy)*(1-score)/2),axis=-1)


def matched(pairs,donor,target):
    # In both modes each prediction uses n-2 rows, without the target's own value.
    P=len(pairs)
    n=len(donor)
    keep=np.ones((P,n),dtype=bool)
    keep[np.arange(P)[:,None],pairs]=False
    third=np.nonzero(keep)[1].reshape(P,n-2)
    total=donor.sum(0)
    joint=np.repeat(((total-donor[pairs].sum(1))/(n-2))[:,None,:],2,axis=1)
    scores={'joint':metrics(joint,target)}
    agg=np.zeros_like(scores['joint'])
    for z in third.T:
        separate=(total-donor[pairs]-donor[z][:,None,:])/(n-2)
        agg+=metrics(separate,target)
    scores['separate']=agg/(n-2)
    return scores,np.full(P,2)


def summarize(values,dy,mask):
    keys=['n','strict','correct','wrong','ties','order','mae','shortfall']
    mask=np.broadcast_to(mask,dy.shape)
    n=int(mask.sum())
    if not n:
        return None
    strict=int((mask&(dy!=0)).sum())
    totals=values[mask].sum(axis=0)
    mae,c,w,t,g=map(float,totals)
    assert abs(c+w+t-strict)<1e-6
    return dict(zip(keys,[n,strict,round(c),round(w),round(t),(c+.5*t)/strict if strict else None,mae/n,g/n]))


def panel(current,previous,D,years,meta,allrows,robust):
    n,Time=current.shape
    assert Time==len(years)*12 and current.shape==previous.shape
    pairs=np.array(list(itertools.combinations(range(n),2)))
    P=len(pairs)
    target=current[pairs]
    dy=target[:,0]-target[:,1]
    dist=D[pairs[:,0],pairs[:,1]]
    masks={'all':True,'near':(dist<=100)[:,None],'far':(dist>100)[:,None],'positive':(target>0).all(1)}
    for i,year in enumerate(years):
        masks[str(year)]=(np.arange(Time)//12==i)[None,:]
    for method,k,power in MODELS:
        if k:
            maps,exp=donors(D,pairs,k,power)
        for timing,observed in (('same',current),('previous',previous)):
            if k:
                scores={mode:metrics((observed[index]*w[:,:,:,None]).sum(2),target)
                        for mode,(index,w) in maps.items()}
                assert np.allclose(scores['separate'][exp==0],scores['joint'][exp==0],rtol=0,atol=1e-12)
            else:
                scores,exp=matched(pairs,observed,target)
                assert np.max(scores['joint'][:,:,1:3])==0
            if method in ('matched','nearest') and timing=='same':
                assert not np.any(scores['separate'][exp==2,:,1:2])
                assert np.array_equal(scores['separate'][exp==2,:,2],(dy[exp==2]!=0).astype(float))
            key=dict(**meta,timing=timing,method=method,k=k or n-2)
            strata={**masks,**{s:(exp==count)[:,None] for count,s in enumerate(('none','one','both'))}}
            for mode,val in scores.items():
                for group,mask in strata.items():
                    r=summarize(val,dy,mask)
                    if r:
                        allrows.append(dict(**key,mode=mode,group=group,**r))
            # Exclude each site's incident evaluation pairs. Donor predictions stay fixed.
            totals=(scores['separate']-scores['joint']).sum(axis=1)
            strict=(dy!=0).sum(axis=1)
            diffs=[]
            for i in range(n):
                use=(pairs!=i).all(axis=1)
                ma,c,w,t,g=totals[use].sum(axis=0)
                diffs.append([ma/(use.sum()*Time),(c+.5*t)/strict[use].sum(),g/(use.sum()*Time)])
            for name,v in zip(('mae','order','shortfall'),np.asarray(diffs).T):
                robust.append(dict(**key,measure=name,n_drops=n,low=float(v.min()),high=float(v.max()),
                           negative=int((v<-TOL).sum()),zero=int((abs(v)<=TOL).sum()),positive=int((v>TOL).sum())))

def stage(folder,out,phase):
    verify(folder)
    idx=list(YEARS).index(phase)
    if idx>0:
        assert (out/list(YEARS)[idx-1]/'scores.csv').exists()
    years=YEARS[phase]
    bank={(y,s,m):v for y,s,m,v in rainfall(folder) if y in (years[0]-1,)+years}
    sites=locations(folder)
    rows,rob,net=[],[],[]
    for network,loc in sites.items():
        names=sorted(s for s in loc if all((y,s,m) in bank for y in (years[0]-1,)+years for m in range(1,13)))
        assert len(loc)-len(names)==int(phase=='roster' and 'Jessore' in loc)
        def panel_matrix(lag):
            return np.array([[bank[y-lag,s,m] for y in years for m in range(1,13)] for s in names],dtype=float)
        D=distances([loc[s] for s in names])
        n=len(names)
        order=np.argsort(D,axis=1,kind='stable')
        assert np.array_equal(np.arange(n),order[:,0])
        sorted_d=np.sort(D,axis=1)
        for k in (1,4,8):
            knn=order[:,1:k+1]
            net.append(dict(phase=phase,network=network,n=n,k=k,
                mutual_pairs=sum(i in knn[j] for i in range(n) for j in knn[i] if i<j),
                cut_ties=int((sorted_d[:,k]==sorted_d[:,k+1]).sum()),
                changed_gauges=sum(s in ('Chittagong','Ambagan_ctg','M.court') for s in names),
                nearby_pairs=int(np.sum(np.triu((D<=100),1)))))
        panel(panel_matrix(0),panel_matrix(1),D,years,dict(phase=phase,network=network,n_sites=n),rows,rob)
    for name,data in [('scores',rows),('jackknife',rob),('network',net)]:
        dump(out/phase/f'{name}.csv',data)
    print('Panel',phase,'scores',len(rows),'deletion summaries',len(rob))
    for r in rows:
        if r['network']=='bmd' and r['method']=='idw4' and r['group'] in ('all','both'):
            print(r['timing'],r['group'],r['mode'],r['n'],r['strict'],round(r['mae'],5),
                  round(r['order'],5),round(r['shortfall'],5))


if __name__=='__main__':
    stage(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
