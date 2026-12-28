# SPDX-License-Identifier: Apache-2.0
"""Offline checks of finite examples, file consistency and aggregate identities."""
from fractions import Fraction as F
import itertools
from collections import Counter,defaultdict
import math
from source import read


def same(a,b):
    assert math.isclose(float(a),float(b),rel_tol=5e-12,abs_tol=3e-9),(a,b)


def tiny_examples():
    for groups in [[0,0,0,1,2],[0,1,2,3,4],[0,0,0,0,1]]:
        n=len(groups)
        for values in itertools.product(range(3),repeat=n):
            mean=F(sum(values),n)
            predicted=[];bound=F(0)
            for fold in set(groups):
                inside=[a for a,b in zip(values,groups) if b==fold]
                outside=[a for a,b in zip(values,groups) if b!=fold]
                bound-=sum(t-mean for t in inside)**2/len(outside)
            for f in groups:
                v=[a for a,b in zip(values,groups) if b!=f]
                predicted.append(F(sum(v),len(v)))
            assert bound==sum((t-mean)*r for t,r in zip(values,predicted))<=0
    # Negative covariance does not imply less than 50% pair credit.
    obs=(0,1,100,10,11,12)
    pred=[F(11)]*3+[F(101,3)]*3
    assert sum((v-F(sum(obs),6))*p for v,p in zip(obs,pred))<0
    assert sum(F(1,2) if pred[i]==pred[j] else int((obs[i]>obs[j])==(pred[i]>pred[j]))
        for i,j in itertools.combinations(range(6),2))==9
    for n in range(3,10):
        counts=Counter()
        alternate=Counter()
        for i,j,z in itertools.permutations(range(n),3):
            counts[i,j]+=1
            alternate[i,z]+=1
            a,b,c=i*i,j*j,z*z
            total=sum(x*x for x in range(n))
            assert (total-a-c)-(total-b-c)==b-a
        assert counts==alternate and set(counts.values())=={n-2}


def outcome(r):
    n,strict,c,w,t=map(int,(r[k] for k in ('n','strict','correct','wrong','ties')))
    assert n>=strict>0 and min(c,w,t)>=0 and strict==c+w+t
    same(r['order'],(c+t*.5)/strict)
    assert float(r['shortfall'])>=0


def merge(allrow,subs):
    for var in ('n','strict','correct','wrong','ties'):
        assert int(allrow[var])==sum(int(s[var]) for s in subs)
    for var in ('mae','shortfall'):
        if var in allrow:
            same(float(allrow[var]),sum(int(s['n'])*float(s[var]) for s in subs)/int(allrow['n']))


def check(out):
    tiny_examples()
    src=read(out/'source.csv')
    assert len(src)==47 and sum(int(r['rows']) for r in src)==16755
    assert sum(int(r['unique_keys']) for r in src)==16736
    assert sum(int(r['eight_plus_zeros']) for r in src)==8
    cov=read(out/'followup'/'coverage.csv')[0]
    assert int(cov['keys'])+int(cov['double_keys'])+3*int(cov['quadruple_keys'])==int(cov['total_rows'])
    exposure=read(out/'official'/'exposure.csv')
    assert len(exposure)==10 and sum(int(r['n_test']) for r in exposure)==16755
    assert sum(int(r['duplicate_training_key']) for r in exposure)==34
    for r in exposure:
        assert r['n_test']==r['seen_station_month']==r['other_station_same_date']
    for r in read(out/'official'/'identity.csv'):
        assert int(r['n_negative'])+int(r['n_zero'])==int(r['keys'])
        same(r['covariance'],r['predicted_covariance'])
        assert float(r['covariance'])<0 and float(r['max_group_abs_error'])<1e-6
    for r in read(out/'official'/'scores.csv'):
        if r['scope']=='all':
            folds=[z for z in read(out/'official'/'folds.csv') if z['method']==r['method']]
            assert len(folds)==10 and min(int(t['min_support']) for t in folds)>0
            assert max(float(t['max_abs_diff']) for t in folds)<1e-11
            for var,k in [('mae',1),('rmse',2)]:
                same(float(r[var])**k,sum(int(t['n'])*float(t[var])**k for t in folds)/16755)
    official=defaultdict(dict)
    for r in read(out/'official'/'ordering.csv'):
        outcome(r)
        official[r['method'],r['scope']][r['comparison']]=r
    for groups in official.values():
        merge(groups['all'],[groups['same_fold'],groups['different_fold']])
    panels={}
    for stage in ('pilot','later','roster'):
        table=defaultdict(dict)
        for r in read(out/stage/'scores.csv'):
            outcome(r)
            table[r['network'],r['timing'],r['method'],r['mode']][r['group']]=r
        panels[stage]=table
        for (net,timing,method,mode),d in table.items():
            merge(d['all'],[d['near'],d['far']])
            merge(d['all'],[d[g] for g in ('none','one','both') if g in d])
            merge(d['all'],[v for g,v in d.items() if g.isdigit()])
            if mode=='separate':
                joint=table[net,timing,method,'joint']
                if method=='matched':
                    same(d['all']['mae'],joint['all']['mae'])
                    same(joint['all']['order'],.5)
                    if timing=='same':
                        same(d['all']['order'],0)
                        same(d['all']['shortfall'],2*float(joint['all']['shortfall']))
                else:
                    for k in ('n','mae','strict','order','shortfall'):
                        same(d['none'][k],joint['none'][k])
                    if method=='nearest' and timing=='same':
                        same(d['both']['order'],0)
        for r in read(out/stage/'jackknife.csv'):
            assert int(r['n_drops'])==sum(int(r[k]) for k in ('positive','zero','negative'))
            assert float(r['low'])<=float(r['high'])
        for r in read(out/stage/'network.csv'):
            assert r['cut_ties']=='0'
    for r in read(out/'followup'/'margins.csv'):
        assert int(r['station_count'])-2==int(r['each_frequency'])==int(r['min_frequency'])==int(r['max_frequency'])
        assert float(r['max_month_mae_diff'])<1e-10
    for r in read(out/'followup'/'exchange.csv'):
        outcome(r)
        ref=panels[r['phase']]['bmd',r['timing'],r['method'],'joint']['both' if r['group']=='mutual' else r['group']]
        assert int(r['n'])==int(r['multiple'])*int(ref['n'])
        if r['mode']=='joint' or r['group']=='all':
            same(r['mae'],ref['mae'])
        if r['mode']=='joint':
            same(r['order'],ref['order'])
            same(r['shortfall'],ref['shortfall'])
    joint=defaultdict(dict)
    for r in read(out/'followup'/'joint_folds.csv'):
        outcome(r)
        joint[r['phase'],r['method'],r['mode']][r['group']]=r
        if r['method'] in ('month','date') and r['mode']=='union':
            same(r['order'],.5)
    for (stage,method,mode),p in joint.items():
        merge(p['all'],[p['same_fold'],p['different_fold']])
        if stage=='later' and mode=='official_fold' and method!='idw4':
            same(p['all']['order'],official[method,'later']['all']['order'])
        for k in ('mae','order','shortfall'):
            same(p['same_fold'][k],joint[stage,method,'official_fold']['same_fold'][k])
    print('Exact examples, official aggregates, spatial strata and equal-marginal comparisons passed')
