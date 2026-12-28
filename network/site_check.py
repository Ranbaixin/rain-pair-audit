# SPDX-License-Identifier: Apache-2.0
"""Descriptive station-name, coverage and coordinate sensitivity checks."""
from pathlib import Path
import collections
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from source import dump,rainfall,locations
from geography import distances


def run(folder,out):
    rows=rainfall(folder)
    locations_by_network=locations(folder)
    grid=collections.defaultdict(dict)
    for y,s,m,v in rows:
        grid[y,s][m]=v
    ymap=collections.defaultdict(list)
    for (yr,s),d in grid.items():
        ymap[s].append(yr)
    complete=[tuple(sorted(d.items())) for d in grid.values() if len(d)==12]
    counts=collections.Counter(r[:3] for r in rows)
    hist=collections.Counter(r[3] for r in rows)
    assert len(complete)==len(set(complete))==1391
    assert set(counts.values())=={1,2,4}
    summary=dict(total_rows=len(rows),keys=len(counts),double_keys=list(counts.values()).count(2),
                 quadruple_keys=list(counts.values()).count(4),unique_full_years=len(set(complete)),
                 repeated_annual_profiles=len(complete)-len(set(complete)),
                 station_years=len(grid),site_labels=len(ymap),
                 sites_with_calendar_gaps=sum(max(v)-min(v)+1>len(v) for v in ymap.values()),
                 n_zero=hist[0],n_99=hist[99],n_999=hist[999],n_9999=hist[9999],
                 negative=sum(hist[s] for s in hist if s<0),maximum=max(hist),
                 last_year_sites=len({s for y,s in grid if y==2016}))
    dump(out/'followup'/'coverage.csv',[summary])
    a,b=(locations_by_network[n] for n in ('common_bmd','common_isd'))
    sites=sorted(a)
    assert set(a)==set(b)
    n=len(sites)
    first,second=(distances([place[s] for s in sites]) for place in (a,b))
    from math import sin,cos,radians,sqrt,asin
    def separation(u,v):
        x,y=map(radians,u)
        z,w=map(radians,v)
        return 12742*asin(sqrt(sin((x-z)/2)**2+cos(x)*cos(z)*sin((y-w)/2)**2))
    sep=[separation(a[s],b[s]) for s in sites]
    outrows=[]
    for k in (1,4,8):
        a0=np.argsort(first)[:,1:k+1]
        a1=np.argsort(second)[:,1:k+1]
        keep=[len(set(v)&set(w)) for v,w in zip(a0,a1)]
        outrows.append(dict(n_sites=n,k=k,median_shift_km=float(np.median(sep)),max_shift_km=float(np.max(sep)),
                 unchanged_top_k_sets=keep.count(k),kept_directed_links=sum(keep),all_directed_links=n*k))
    dump(out/'followup'/'coordinates.csv',outrows)
    print('Source coverage',summary)
    print('Coordinates',outrows)


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
