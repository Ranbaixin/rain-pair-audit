# SPDX-License-Identifier: Apache-2.0
"""Original OpenML cross-validation. Raw labels and held-out predictions stay local."""
from pathlib import Path
import csv
import io
import itertools
import collections
import sys
import hashlib
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from source import dump,rainfall,verify,MONTHS

METHODS={'month':[2],'station_month':[1,2],'date':[0,2]}


def splits(folder,n):
    body=(folder/'splits-168889.arff').read_text('ascii').split('@data')[1]
    folds=[{'TRAIN':[],'TEST':[]} for _ in range(10)]
    for kind,j,repeat,f in csv.reader(io.StringIO(body.strip())):
        assert repeat=='0'
        folds[int(f)][kind].append(int(j))
    ids=set(range(n))
    assert sorted(x for z in folds for x in z['TEST'])==list(range(n))
    assert all(set(b['TRAIN']).isdisjoint(b['TEST']) and set(b['TRAIN'])|set(b['TEST'])==ids
               and len(b['TRAIN'])+len(b['TEST'])==n for b in folds)
    return folds


def pipeline(cols):
    from sklearn.tree import DecisionTreeRegressor
    from sklearn.pipeline import Pipeline
    from sklearn.compose import ColumnTransformer
    from sklearn.preprocessing import OrdinalEncoder
    group=ColumnTransformer([('group',OrdinalEncoder(handle_unknown='use_encoded_value',unknown_value=-1),cols)],remainder='drop')
    return Pipeline([('select',group),('regress',DecisionTreeRegressor(criterion='squared_error',random_state=41539))])


def score(pred,real):
    return dict(n=len(real),mae=float(abs(pred-real).mean()),rmse=float(np.mean((pred-real)**2)**.5),
                correlation=float(np.corrcoef(pred,real)[0,1]))


def digest(x):
    return hashlib.sha256(np.asarray(x,dtype='<i8').tobytes()).hexdigest()


def predict(folder,out,private):
    verify(folder)
    rows=rainfall(folder)
    X=np.array([[y,s,MONTHS[m-1]] for y,s,m,v in rows],dtype=object)
    real=np.array([v for y,s,m,v in rows],dtype=np.float64)
    n=len(real)
    folds=splits(folder,n)
    fidx=np.full(n,-1)
    for fold,b in enumerate(folds):
        fidx[b['TEST']]=fold
    exact=collections.Counter(r[:3] for r in rows)
    zeros=collections.Counter((y,s) for y,s,m,v in set(rows) if v==0)
    unique=np.array([exact[r[:3]]==1 for r in rows])
    sparse=np.array([zeros[r[:2]]>=8 for r in rows])
    tables={'folds':[],'scores':[],'exposure':[],'identity':[],'ordering':[]}
    for f,b in enumerate(folds):
        tr,te=b['TRAIN'],b['TEST']
        indexes=collections.defaultdict(list)
        calendar=collections.defaultdict(set)
        cells=collections.Counter()
        for j in tr:
            y,s,m,v=rows[j]
            indexes[s,m].append(y)
            calendar[y,m].add(s)
            cells[y,s,m]+=1
        seen=repeated=prior=future=simultaneous=0
        for j in te:
            y,s,m,v=rows[j]
            seen+=int(bool(indexes[s,m]))
            prior+=int(min(indexes[s,m])<y)
            future+=int(max(indexes[s,m])>y)
            simultaneous+=int(bool(calendar[y,m]-{s}))
            repeated+=int(cells[y,s,m]>0)
        tables['exposure'].append(dict(fold=f,n_train=len(tr),n_test=len(te),seen_station_month=seen,
              prior_station_month=prior,future_station_month=future,other_station_same_date=simultaneous,
              duplicate_training_key=repeated,train_digest=digest(tr),test_digest=digest(te)))
    private.mkdir(exist_ok=True,parents=True)
    for method,cols in METHODS.items():
        keys=[tuple(r[j] for j in cols) for r in rows]
        predictions=np.zeros(n)
        for f,b in enumerate(folds):
            train,test=b['TRAIN'],b['TEST']
            model=pipeline(cols).fit(X[train],real[train])
            pred=model.predict(X[test])
            predictions[test]=pred
            altered=X[test].copy()
            for j in set(range(3))-set(cols):
                altered[:,j]=9999 if not j else 'UNUSED'
            assert np.array_equal(pred,model.predict(altered))
            agg=collections.defaultdict(list)
            for j in train:
                agg[keys[j]].append(int(real[j]))
            groups=[agg[keys[j]] for j in test]
            assert all(groups)
            ref=np.array([sum(x)/len(x) for x in groups])
            diff=float(np.max(abs(pred-ref)))
            assert diff<1e-11
            tables['folds'].append(dict(method=method,fold=f,training_keys=len(agg),min_support=min(map(len,groups)),
                max_abs_diff=diff,**score(pred,real[test])))
        with (private/(method+'.csv')).open('x') as writer:
            writer.write('fold,row_id,prediction\n')
            for f,b in enumerate(folds):
                for j in b['TEST']:
                    writer.write(f'{f},{j},{predictions[j]:.17g}\n')
        for scope,idx in [('all',np.ones(n,dtype=bool)),('no_repeats',unique),('no_sparse',~sparse),
                          ('both_filters',unique&~sparse)]:
            tables['scores'].append(dict(method=method,scope=scope,**score(predictions[idx],real[idx])))
        print(method,tables['scores'][-4],flush=True)
        identity(method,keys,fidx,real,predictions,tables)
        ordering(method,rows,fidx,real,predictions,tables,unique)
    for name,data in tables.items():
        dump(out/'official'/f'{name}.csv',data)
    print('Official folds verified',len(folds),'prediction checks',len(METHODS)*n)

def identity(method,keys,fold,y,pred,tables):
    groups=collections.defaultdict(list)
    for j,k in enumerate(keys):
        groups[k].append(j)
    total=predicted=within_x=within_y=0.
    negative=zero=0
    min_size=len(y)
    maxerr=0.
    for ids in groups.values():
        n=len(ids)
        min_size=min(n,min_size)
        m=y[ids].mean()
        z=y[ids]-m
        p=pred[ids]-pred[ids].mean()
        empirical=float(z@p)
        base=0.
        for f in set(fold[ids]):
            sub=z[fold[ids]==f]
            q=len(sub)
            assert q<n
            base-=float(sub.sum()**2/(n-q))
        assert abs(empirical-base)<1e-6
        maxerr=max(maxerr,abs(empirical-base))
        negative+=int(base<-1e-9)
        zero+=int(base>=-1e-9)
        total+=empirical
        predicted+=base
        within_y+=float(z@z)
        within_x+=float(p@p)
    tables['identity'].append(dict(method=method,keys=len(groups),min_n=min_size,n_negative=negative,n_zero=zero,
        covariance=total/len(y),predicted_covariance=predicted/len(y),max_group_abs_error=maxerr,
        centered_corr=total/(within_x*within_y)**.5))


def ordering(method,rows,fold,y,pred,tables,unique):
    dates=collections.defaultdict(list)
    for j,(yr,station,m,_) in enumerate(rows):
        dates[yr,m].append(j)
    ab=np.array([(i,j) for ids in dates.values() for i,j in itertools.combinations(ids,2) if rows[i][1]!=rows[j][1]])
    i,j=ab.T
    delta=y[i]-y[j]
    diff=pred[i]-pred[j]
    decision=np.where(abs(diff)<=1e-9,0,np.sign(diff))
    margin=np.sign(delta)*decision
    clean=unique[i]&unique[j]
    period=np.array([2012<=rows[index][0]<=2015 for index in i])
    for scope,select in [('all',np.ones(len(i),bool)),('no_repeats',clean),('later',period)]:
        for overlap,eligible in [('all',True),('same_fold',fold[i]==fold[j]),('different_fold',fold[i]!=fold[j])]:
            mask=select&eligible
            strict=mask&(delta!=0)
            c,w,t=(int((strict&(margin==v)).sum()) for v in (1,-1,0))
            assert c+w+t==int(strict.sum())
            tables['ordering'].append(dict(method=method,scope=scope,comparison=overlap,n=int(mask.sum()),
                strict=int(strict.sum()),correct=c,wrong=w,ties=t,order=(c+.5*t)/int(strict.sum()),
                shortfall=float((abs(delta[mask])*(1-margin[mask])/2).mean())))


if __name__=='__main__':
    predict(*map(Path,sys.argv[1:]))
