# SPDX-License-Identifier: Apache-2.0
"""Independent check from ARFF and public station catalogs. No sklearn or fitted estimator."""
from pathlib import Path
from collections import Counter,defaultdict
import calendar
import csv
import hashlib
import statistics
import subprocess
import sys
import numpy as np

ERRORS=defaultdict(float)
COUNTS=Counter()


def compare(name,x,y):
    d=float(abs(float(x)-float(y)))
    assert d<2e-8,(name,x,y,d)
    ERRORS[name]=max(ERRORS[name],d)


def read(path):
    return list(csv.DictReader(path.read_text(encoding='utf8').splitlines()))


def panel_data(folder):
    lines=(folder/'rainfall.arff').read_text('ascii').strip().splitlines()
    rows=[r.split(',') for r in lines if r and r[0].isdigit()]
    years=np.array([int(r[0]) for r in rows])
    station=np.array([r[1] for r in rows])
    mm=np.array([list(calendar.month_name).index(r[2]) for r in rows])
    y=np.array([int(r[-1]) for r in rows])
    folds=np.full(len(y),-1)
    order=[]
    for line in (folder/'splits-168889.arff').read_text('ascii').splitlines():
        if line.startswith('TEST,'):
            _,j,repeat,f=line.split(',')
            assert repeat=='0' and folds[int(j)]==-1
            folds[int(j)]=int(f)
            order.append((int(f),int(j)))
    assert min(folds)==0 and len(y)==len(order)==16755
    keys={'month':list(mm),'station_month':list(zip(station,mm)),'date':list(zip(years,mm))}
    return y,years,station,mm,folds,order,keys


def networks(folder):
    mapping=read(Path(__file__).resolve().parent/'crosswalk.csv')
    p=subprocess.check_output(['pdftotext','-layout','-f','8','-l','8',str(folder.resolve()/'stations.pdf'),'-'])
    fields=[line.split() for line in p.decode('utf8').splitlines() if line.strip() and line.strip()[0].isdigit()]
    coords={f[1]:(float(f[-4]),float(f[-3])) for f in fields if f[0].isdigit() and len(f[0])==5}
    assert len(coords)==35
    bmd={r['station']:coords[r['wmo']] for r in mapping}
    certain={r['station']:coords[r['wmo']] for r in mapping if r['match']!='ambiguity'}
    station_list={r['wmo']+'0':r['station'] for r in mapping}
    noaa={}
    with (folder/'isd-history.csv').open(encoding='latin1') as f:
        for row in csv.reader(f):
            if row[0] in station_list and row[1]=='99999' and row[3]=='BG' and int(row[9])<=20080101<=20151231<=int(row[10]):
                noaa[station_list[row[0]]]=(float(row[6]),float(row[7]))
    assert len(noaa)==31 and len(certain)==30
    return {'bmd':bmd,'common_isd':noaa,'unambiguous':certain,'common_bmd':{s:bmd[s] for s in noaa}}


def pair_loss(a,b,x,z):
    valid=(a!=b)
    ties=(abs(x-z)<=1e-9)&valid
    good=((a>b)==(x>z))&valid&~ties
    bad=valid&~ties&~good
    wrong_loss=np.where(bad,abs(a-b),np.where(ties,abs(a-b)*.5,0.))
    return np.stack(((abs(a-x)+abs(b-z))*.5,good,bad,ties,wrong_loss),axis=-1)


def totals(loss):
    t=loss.reshape(-1,5).sum(0)
    n=loss.size//5
    c,w,u=map(int,t[1:4])
    return dict(n=n,strict=c+w+u,correct=c,wrong=w,ties=u,
                order=(c+.5*u)/(c+w+u),mae=t[0]/n,shortfall=t[4]/n)


def verify_row(label,r,loss):
    for k,val in totals(loss).items():
        if k in r:
            compare(label,r[k],val)
    COUNTS[label]+=1


def raw_folds(records,out,private):
    y,yrs,site,month,f,order,keys=records
    h=y.astype(float)
    bydate=defaultdict(list)
    for idx,g in enumerate(keys['date']):
        bydate[g].append(idx)
    ab=np.array([(i,j) for rows in bydate.values() for m,i in enumerate(rows) for j in rows[m+1:] if site[i]!=site[j]])
    a,b=ab.T
    cell=list(zip(site,yrs,month))
    counts=Counter(cell)
    unique=np.array([counts[k]==1 for k in cell])
    zeros=Counter(k[:2] for k in {cell[i] for i in range(len(y)) if not y[i]})
    clean=np.array([zeros[k[:2]]<8 for k in cell])
    group_ids={}
    for model,group in keys.items():
        data=read(private/(model+'.csv'))
        assert [(int(r['fold']),int(r['row_id'])) for r in data]==order
        pred=np.empty(len(y))
        for r in data:
            pred[int(r['row_id'])]=float(r['prediction'])
        lookup=defaultdict(list)
        for j,k in enumerate(group):
            lookup[k].append(j)
        ids=[np.array(lookup[k]) for k in lookup]
        group_ids[model]={k:u for k,u in zip(lookup,ids)}
        centered_y=h.copy()
        centered_p=pred.copy()
        for u in ids:
            centered_y[u]-=h[u].mean()
            centered_p[u]-=pred[u].mean()
            for fold in np.unique(f[u]):
                selected=u[f[u]==fold]
                other=u[f[u]!=fold]
                compare('prediction',abs(pred[selected]-h[other].mean()).max(),0)
        r=next(r for r in read(out/'official'/'identity.csv') if r['method']==model)
        compare('covariance',r['covariance'],np.mean(centered_p*centered_y))
        compare('within_corr',r['centered_corr'],np.corrcoef(centered_p,centered_y)[0,1])
        for t in ('scores','folds'):
            for r in read(out/'official'/(t+'.csv')):
                if r['method']!=model:
                    continue
                ix=f==int(r['fold']) if t=='folds' else {'all':np.ones(len(y),bool),'no_repeats':unique,
                    'no_sparse':clean,'both_filters':unique&clean}[r['scope']]
                compare('official_mae',r['mae'],np.mean(abs(pred[ix]-y[ix])))
                compare('official_rmse',r['rmse'],np.sqrt(np.mean((pred[ix]-y[ix])**2)))
                compare('official_corr',r['correlation'],np.corrcoef(pred[ix],h[ix])[0,1])
                COUNTS[t]+=1
        losses=pair_loss(h[a],h[b],pred[a],pred[b])
        for r in read(out/'official'/'ordering.csv'):
            if r['method']==model:
                use=np.ones(len(a),bool)
                if r['comparison']!='all':
                    use&=(f[a]==f[b])==(r['comparison']=='same_fold')
                if r['scope']=='later':
                    use&=((yrs[a]>=2012)&(yrs[a]<=2015))
                if r['scope']=='no_repeats':
                    use&=unique[a]&unique[b]
                verify_row('ordering',r,losses[use])
    return group_ids

def geodist(coords):
    # Angles between unit vectors on a sphere. Uses atan2 rather than haversines.
    phi,l=np.radians(np.asarray(coords)).T
    vectors=np.column_stack((np.cos(phi)*np.cos(l),np.cos(phi)*np.sin(l),np.sin(phi)))
    return 6371*np.arctan2(np.linalg.norm(np.cross(vectors[:,None],vectors[None,:]),axis=2),vectors@vectors.T)


def local_predictions(D,values,k,power):
    n,T=values.shape
    rank=np.argsort(D,kind='stable')[:,1:k+2]
    plans=np.zeros((n,n,n),float)
    for i in range(n):
        for j in range(n):
            # j==i is the single omission, otherwise omit i and j together.
            nbr=[q for q in rank[i] if q!=j][:k]
            w=np.reciprocal(np.square(D[i,nbr])) if power==2 else np.ones(k)
            plans[i,j,nbr]=w/w.sum()
    return plans@values,plans[np.arange(n),np.arange(n)]>0


def verify_geo(rows,drops,D,y,v,method,i,j,years,extra):
    n,T=v.shape
    x,z=y[i],y[j]
    if method=='matched':
        # Independent expectation for point losses over deletion of the extra station.
        a=np.array([np.mean(np.delete(v,[u,w],axis=0),axis=0) for u,w in zip(i,j)])
        joint=pair_loss(x,z,a,a)
        individual=np.zeros((n,T))
        np.add.at(individual,i,abs(x-a))
        np.add.at(individual,j,abs(z-a))
        separate=pair_loss(x,z,v[j],v[i])
        separate[:,:,0]=(individual[i]+individual[j]-2*joint[:,:,0])/(2*(n-2))
        flags=np.full(len(i),2)
    else:
        k,power={'nearest':(1,0),'mean4':(4,0),'idw4':(4,2),'idw8':(8,2)}[method]
        proj,links=local_predictions(D,v,k,power)
        flags=links[i,j].astype(int)+links[j,i].astype(int)
        separate=pair_loss(x,z,proj[i,i],proj[j,j])
        joint=pair_loss(x,z,proj[i,j],proj[j,i])
    masks={'all':True,'near':(D[i,j]<=100)[:,None],'far':(D[i,j]>100)[:,None],'positive':(x>0)&(z>0),
           'none':(flags==0)[:,None],'one':(flags==1)[:,None],'both':(flags==2)[:,None]}
    masks.update({str(a):np.repeat(np.array(years)==a,12)[None,:] for a in years})
    for r in rows:
        current=joint if r['mode']=='joint' else separate
        use=np.broadcast_to(masks[r['group']],x.shape)
        verify_row('panel',r,current[use])
    diff=[]
    strict=(x!=z).sum(1)
    delta=(separate-joint).sum(1)
    # Remove incident contributions by subtraction from totals.
    for site in range(n):
        lost=(i==site)|(j==site)
        num=delta.sum(0)-delta[lost].sum(0)
        den=T*(len(i)-lost.sum())
        diff.append([num[0]/den,(num[1]+num[3]/2)/(strict.sum()-strict[lost].sum()),num[4]/den])
    for r in drops:
        vals=np.array(diff)[:,['mae','order','shortfall'].index(r['measure'])]
        compare('drop',r['low'],vals.min())
        compare('drop',r['high'],vals.max())
        assert int(r['negative'])==sum(vals<-1e-9) and int(r['positive'])==sum(vals>1e-9)
        COUNTS['drop']+=1
    if not extra or method=='matched':
        return
    # Cycle over each omitted third station. Score all pairs among the others.
    for group,mask in [('all',True),('mutual',masks['both']),('near',masks['near'])]:
        which=np.broadcast_to(mask,(len(i),1))[:,0]
        for mode in ('joint','third'):
            r=next(r for r in extra if r['mode']==mode and r['group']==group)
            values=[]
            for site in range(n):
                use=which&(i!=site)&(j!=site)
                if mode=='joint':
                    values.append(joint[use])
                else:
                    values.append(pair_loss(x[use],z[use],proj[i[use],site],proj[j[use],site]))
            verify_row('third',r,np.concatenate(values,axis=0))
            del values


def verify_folds(rows,ids,D,records,groups,i,j):
    y,years,s,month,fold,_,keys=records
    n,T=ids.shape
    P=len(i)
    both=ids[np.stack((i,j))]
    same=fold[both[0]]==fold[both[1]]
    for model in ('date','month','station_month','idw4'):
        known={}
        for regime in (('official_fold','union') if model=='idw4' else ('official_fold','remove_partner','union')):
            output=np.zeros((2,P,T))
            if model=='idw4':
                fs=fold[ids]
                for t in range(T):
                    for lo in np.unique(fs[:,t]):
                        for hi in np.unique(fs[:,t]):
                            examples=np.where((fs[i,t]==lo)&(fs[j,t]==hi))[0]
                            if len(examples)==0:
                                continue
                            for side,used in enumerate((i,j)):
                                excluded={lo,hi} if regime=='union' else {(lo,hi)[side]}
                                ok=[r for r in range(n) if fs[r,t] not in excluded]
                                for gauge in np.unique(used[examples]):
                                    ks=(t,gauge,*sorted(excluded))
                                    if ks not in known:
                                        top=sorted(ok,key=lambda k:D[gauge,k])[:4]
                                        known[ks]=np.average(y[ids[top,t]],weights=D[gauge,top]**-2)
                                    use=examples[used[examples]==gauge]
                                    output[side,use,t]=known[ks]
            else:
                for side in (0,1):
                    for index,(a,b) in enumerate(zip(both[side].ravel(),both[1-side].ravel())):
                        key=keys[model][a]
                        deleted=fold[b] if regime=='union' else -1
                        row=b if regime=='remove_partner' and key==keys[model][b] and fold[a]!=fold[b] else -1
                        label=(key,fold[a],deleted,row)
                        if label not in known:
                            allrows=groups[model][key]
                            use=(fold[allrows]!=fold[a])&(fold[allrows]!=deleted)&(allrows!=row)
                            known[label]=y[allrows[use]].mean()
                        output[side].flat[index]=known[label]
            loss=pair_loss(y[both[0]],y[both[1]],*output)
            for r in rows:
                if r['method']==model and r['mode']==regime:
                    choice={'all':np.ones_like(same),'same_fold':same,'different_fold':~same}[r['group']]
                    verify_row('fold_union',r,loss[choice])

def run(folder,out,private):
    records=panel_data(folder)
    y,yrs,site,month,f,order,keys=records
    gid=raw_folds(records,out,private)
    print('Independent group-mean predictions, order and covariance passed',flush=True)
    places=networks(folder)
    where={(str(s),int(yr),int(mm)):q for q,(s,yr,mm) in enumerate(zip(site,yrs,month))}
    for phase,years in [('pilot',range(2009,2012)),('later',range(2012,2016)),('roster',range(2016,2017))]:
        scores=read(out/phase/'scores.csv')
        drops=read(out/phase/'jackknife.csv')
        extra=[r for r in read(out/'followup'/'exchange.csv') if r['phase']==phase]
        for net,loc in places.items():
            labels=sorted([s for s in loc if all((s,yr,m) in where for yr in years for m in range(1,13))])
            ids=lambda lag:np.array([[where[s,yr-lag,m] for yr in years for m in range(1,13)] for s in labels])
            D=geodist([loc[s] for s in labels])
            i,j=np.triu_indices(len(labels),1)
            for method in ('nearest','idw4','mean4','idw8','matched'):
                for timing,lag in (('same',0),('previous',1)):
                    select=lambda t:[r for r in t if r.get('network','bmd')==net and r['method']==method and r['timing']==timing]
                    verify_geo(select(scores),select(drops),D,y[ids(0)],y[ids(lag)],method,i,j,years,select(extra))
            if net=='bmd':
                refs=[r for r in read(out/'followup'/'joint_folds.csv') if r['phase']==phase]
                verify_folds(refs,ids(0),D,records,gid,i,j)
        print('Independent geometry, station exchange and two-fold controls',phase,flush=True)
    assert COUNTS=={'panel':2224,'drop':360,'third':144,'fold_union':99,'ordering':27,'scores':12,'folds':30}
    print('Table checks',dict(COUNTS))
    print('Maximum absolute differences',dict(ERRORS))


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
