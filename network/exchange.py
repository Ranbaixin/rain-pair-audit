# SPDX-License-Identifier: Apache-2.0
"""Exploratory exchange of third stations and union of two test folds."""
from pathlib import Path
import sys
import itertools
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geography import distances,donors,metrics,MODELS,YEARS
from official import splits,METHODS
from source import dump,rainfall,locations


def add(output,key,mode,values,diff,groups,multiple=1):
    for label,take in groups.items():
        mask=np.broadcast_to(take,diff.shape)
        n=int(mask.sum())*multiple
        if not n:
            continue
        nonzero=int(((diff!=0)&mask).sum())*multiple
        ae,c,w,t,gap=values[mask].sum(axis=0)
        assert int(c+w+t)==nonzero
        output.append(dict(**key,mode=mode,group=label,multiple=multiple,n=n,strict=nonzero,
           correct=int(c),wrong=int(w),ties=int(t),order=float((c+t*.5)/nonzero),
           mae=float(ae/n),shortfall=float(gap/n)))


def paired(phase,pairs,current,previous,D,output,checks):
    n,L=current.shape
    P=len(pairs)
    kother=n-2
    target=current[pairs]
    diff=target[:,0]-target[:,1]
    mask=np.ones((P,n),bool)
    mask[np.arange(P)[:,None],pairs]=False
    third=np.nonzero(mask)[1].reshape(P,kother)
    # Check the exact empirical multiplicities for every ordered target and omitted station.
    expected=np.full((n,n),kother,dtype=int)
    np.fill_diagonal(expected,0)
    counts=np.zeros_like(expected)
    joint_counts=np.zeros_like(expected)
    for z in third.T:
        for direction in (0,1):
            i=pairs[:,direction]
            j=pairs[:,1-direction]
            np.add.at(counts,(i,z),1)
            np.add.at(joint_counts,(i,j),1)
    assert np.array_equal(counts,joint_counts) and np.array_equal(counts,expected)
    for method,k,power in MODELS[:-1]:
        roster,exposure=donors(D,pairs,k,power)
        index,w=roster['joint']
        groups={'all':True,'mutual':(exposure==2)[:,None],
                'near':(D[pairs[:,0],pairs[:,1]]<=100)[:,None]}
        for timing,donor in [('same',current),('previous',previous)]:
            common=(donor[index]*w[:,:,:,None]).sum(2)
            assess=np.zeros((n,n,L))
            for direction in (0,1):
                assess[pairs[:,direction],pairs[:,1-direction]]=common[:,direction]
            baseline=metrics(common,target)*kother
            separate=np.zeros_like(baseline)
            for z in third.T:
                x=assess[pairs,z[:,None]]
                separate+=metrics(x,target)
            key=dict(phase=phase,timing=timing,method=method)
            add(output,key,'joint',baseline,diff,groups,kother)
            add(output,key,'third',separate,diff,groups,kother)
            # All point losses agree for each date on the complete panel.
            residual=float(np.max(np.abs(((baseline-separate)[:,:,0]).sum(axis=0)/(P*kother))))
            assert residual<1e-10
            checks.append(dict(**key,station_count=n,ordered_pairs=n*(n-1),each_frequency=kother,
                min_frequency=int(counts[~np.eye(n,dtype=bool)].min()),
                max_frequency=int(counts.max()),max_month_mae_diff=residual))


def fold_weighted(pairs,D,observed,fid):
    n=observed.shape[0]
    P=len(pairs)
    out={key:np.empty((P,2,observed.shape[1])) for key in ('official_fold','union')}
    for t,fts in enumerate(fid.T):
        self_fold=fts[pairs]
        base=fts[None,None,:]==self_fold[:,:,None]
        joint=base|base[:,::-1,:]
        for mode,removed in [('official_fold',base),('union',joint)]:
            d=np.where(removed,np.inf,D[pairs])
            use=np.argsort(d,axis=2,kind='stable')[:,:,:4]
            ds=np.take_along_axis(d,use,axis=2)
            assert np.isfinite(ds).all() and np.min(ds)>0
            w=1/ds**2
            out[mode][:,:,t]=np.sum(observed[use,t]*w,axis=2)/w.sum(2)
    return out


def calendar_predictions(rows,fold,ids,method):
    group_keys=[tuple(r[j] for j in METHODS[method]) for r in rows]
    lookup={key:i for i,key in enumerate(sorted(set(group_keys)))}
    index=np.array([lookup[k] for k in group_keys])
    rain=np.array([r[3] for r in rows])
    counts=np.zeros((len(lookup),10),np.int64)
    totals=np.zeros_like(counts)
    np.add.at(counts,(index,fold),1)
    np.add.at(totals,(index,fold),rain)
    h=index[ids]
    f=fold[ids]
    g=f[:,::-1]
    changed=f!=g
    same_key=h==h[:,::-1]
    a=totals.sum(1)[h]-totals[h,f]
    b=counts.sum(1)[h]-counts[h,f]
    remove=changed&same_key
    b2=b-changed*counts[h,g]
    assert min(b2.min(),b.min() - 1)>0
    return {'official_fold':a/b,'remove_partner':(a-remove*rain[ids[:,::-1]])/(b-remove),
            'union':(a-changed*totals[h,g])/b2}


def evaluate_folds(phase,pairs,D,ids,current,rows,fold,output):
    truth=current[pairs]
    diff=truth[:,0]-truth[:,1]
    test=ids[pairs]
    fs=fold[test]
    same=fs[:,0]==fs[:,1]
    groups={'all':True,'same_fold':same,'different_fold':~same}
    for method in (*METHODS,'idw4'):
        key=dict(phase=phase,method=method)
        if method=='idw4':
            estimates=fold_weighted(pairs,D,current,fold[ids])
        else:
            estimates=calendar_predictions(rows,fold,test,method)
        for mode,p in estimates.items():
            if method in ('date','month') and mode=='union':
                assert np.array_equal(p[:,0],p[:,1])
            assert np.array_equal(estimates['official_fold'].transpose((0,2,1))[same],p.transpose((0,2,1))[same])
            add(output,key,mode,metrics(p,truth),diff,groups)

def run(folder,out):
    raw=rainfall(folder)
    where={(r[0],r[1],r[2]):j for j,r in enumerate(raw)}
    loc=locations(folder)['bmd']
    fold=np.full(len(raw),-1)
    for f,ab in enumerate(splits(folder,len(raw))):
        fold[ab['TEST']]=f
    observed=np.array([r[-1] for r in raw],float)
    extra,proof,folds=[],[],[]
    for phase,years in YEARS.items():
        names=sorted(s for s in loc if (years[-1],s,12) in where)
        ids=lambda lag:np.array([[where[y-lag,s,m] for y in years for m in range(1,13)] for s in names])
        D=distances([loc[s] for s in names])
        pairs=np.array(list(itertools.combinations(range(len(names)),2)))
        current=observed[ids(0)]
        paired(phase,pairs,current,observed[ids(1)],D,extra,proof)
        evaluate_folds(phase,pairs,D,ids(0),current,raw,fold,folds)
    for name,rows in [('exchange',extra),('margins',proof),('joint_folds',folds)]:
        dump(out/'followup'/f'{name}.csv',rows)
        print(name,len(rows))
    for row in extra+folds:
        if row.get('timing','same')=='same' and row['phase']=='later' and row['method'] in ('idw4','date'):
            print(row['method'],row['mode'],row['group'],*[round(row[k],5) for k in ('mae','order','shortfall')])


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
