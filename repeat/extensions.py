"""Two explicitly exploratory analyses. See CALENDAR.md and LOCATION_FOLLOWUP.md."""
from collections import defaultdict
from itertools import permutations
from pathlib import Path
import math
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from source import REGIONS, BLOCKS, HERE, read, records, cohort, distinct, schedule, emit
from measure import Network, fixed, TOL
from positions import covering, projection, eligible


def distance(p,q):
    a,b = map(math.radians,p[:2])
    c,d = map(math.radians,q[:2])
    u=math.sin((a-c)/2)**2 + math.cos(a)*math.cos(c)*math.sin((b-d)/2)**2
    return 12_742_000*math.asin(math.sqrt(u))


def replace_coordinates(tables,d,b,keys,bydate,profiles):
    old=bydate[b*100+1]
    new={}
    for key in keys:
        if eligible(profiles[key],b,old[key][:3]) not in {"accepted","coordinate","altitude"}:
            continue
        place,=[p[2:] for p in profiles[key][0] if p[0]<=f"{b}-01-01" and p[1]>=f"{b+4}-12-31"]
        new[key]=place
    new=distinct(new)
    codes=sorted(new)
    a=Network({k:old[k] for k in codes}).graph(4)
    bgraph=Network(new).graph(4)
    distances=np.array([distance(old[k],new[k]) for k in codes])
    hist=np.bincount(np.searchsorted([1,10,100,1000],distances,side="left"), minlength=5)
    tables["changes"].append(dict(department=d,start=b,sites=len(codes),edges=a.sum(),
        retained=(a & bgraph).sum(),changed=(a & ~bgraph).sum(),
        **dict(zip(("to_1m","to_10m","to_100m","to_1km","over_1km"),hist,strict=True))))
    fixed(tables,d,b,"catalog",codes,bydate)
    newdates={t:{key:(*coord,site[key][3]) for key,coord in new.items()} for t,site in bydate.items()}
    fixed(tables,d,b,"history",codes,newdates)


def sign(mat):
    return np.where(np.abs(mat)<=TOL, 0, np.sign(mat))


def decomposition(tables,d,b,keys,bydate):
    t=schedule(b)
    x=np.asarray([[bydate[y][i][3] for y in t[12:]] for i in keys],dtype=float)
    g=Network({i:bydate[t[0]][i] for i in keys})
    first,joint=g.predictions(x,"inverse4")
    p,q,masks=g.groups("inverse4")
    for group in ("all","mutual"):
        i,j=p[masks[group]],q[masks[group]]
        target=(x[i]-x[j]).reshape(-1,4,12)
        h=(sign(joint[i,j]-joint[j,i])-sign(first[i]-first[j])).reshape(-1,4,12)*0.5
        for measure,z,denom in [("order",np.sign(target),np.count_nonzero(target)),
                                ("loss",target,target.size)]:
            matrix=np.einsum("jam,jbm->ab",z,h)/denom
            same=float(np.trace(matrix))
            between=float(4*np.sum(z.mean(axis=1)*h.mean(axis=1))/denom)
            within=float(np.sum((z-z.mean(axis=1,keepdims=True))*(h-h.mean(axis=1,keepdims=True)))/denom)
            all24=[]
            none=[]
            for perm in permutations(range(4)):
                val=sum(matrix[i,j] for i,j in enumerate(perm))
                all24.append(val)
                if all(i!=j for i,j in enumerate(perm)):
                    none.append(val)
            assert len(none)==9
            np.testing.assert_allclose([same,between,between-within/3],
                                       [between+within,np.mean(all24),np.mean(none)],atol=2e-10,rtol=0)
            tables["calendar"].append(dict(department=d,start=b,stratum=group,metric=measure,
                denominator=denom,aligned=same,all_mean=between,covariance=within,
                different_mean=float(np.mean(none)),min_24=min(all24),max_24=max(all24),
                min_9=min(none),max_9=max(none)))


def main(root,output,calendar_only=False):
    tables=defaultdict(list)
    for d in REGIONS:
        rows=records(root,d)
        panels={b:cohort(rows,d,b) for b in BLOCKS}
        ids=set().union(*(set(keys) for _,keys,_ in panels.values()))
        if not calendar_only:
            pos,src=projection(covering(root,d,ids),ids)
            assert src==next(r["projection_sha256"] for r in read(HERE/"history.csv") if r["department"]==d)
        for b,(_,keys,bydate) in panels.items():
            if not calendar_only:
                replace_coordinates(tables,d,b,keys,bydate,pos)
            decomposition(tables,d,b,keys,bydate)
    for name,values in tables.items():
        emit(output/(name+".csv"),values)
        print(name,len(values))


if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]),"--calendar-only" in sys.argv)
