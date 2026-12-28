# SPDX-License-Identifier: Apache-2.0
"""Local data access, station links, order checks and shared output routines."""
from pathlib import Path
import calendar
import collections
import csv
import hashlib
import io
import re
import subprocess
import urllib.request

ROOT=Path(__file__).resolve().parent
MONTHS='January February March April May June July August September October November December'.split()
H=hashlib.sha256


def dump(path,rows):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x',encoding='utf8',newline='') as fout:
        writer=csv.DictWriter(fout,list(rows[0]),lineterminator='\n')
        writer.writeheader()
        for r in rows:
            assert r.keys()==rows[0].keys()
            writer.writerow({k:format(v,'.15g') if isinstance(v,float) else v for k,v in r.items()})


def read(path):
    with path.open(encoding='utf8',newline='') as f:
        return list(csv.DictReader(f))


def verify(folder,fetch=False):
    if fetch:
        folder.mkdir(parents=True,exist_ok=True)
    for r in read(ROOT/'inputs.csv'):
        path=folder/r['name']
        download=fetch and not path.exists()
        if download:
            req=urllib.request.Request(r['url'],headers={'User-Agent':'Open-Data-Replication/1.0'})
            assert req.full_url.startswith('https://')
            with urllib.request.urlopen(req,timeout=90) as resp:
                assert resp.status==200 and resp.geturl().startswith('https://')
                b=resp.read(24000001)
            assert len(b)<=24000000
        else:
            b=path.read_bytes()
        if H(b).hexdigest()!=r['sha256'] or len(b)!=int(r['bytes']):
            assert r['name']=='isd-history.csv',r['name']
            assert noaa_digest(noaa(b))==(ROOT/'isd-selected.sha256').read_text().strip()
            print('Updated NOAA directory, identical analysis projection')
        if download:
            with path.open('xb') as f:
                f.write(b)


def station_map():
    rows=read(ROOT/'crosswalk.csv')
    keys={r['station']:int(r['wmo']) for r in rows}
    assert len(keys)==len(set(keys.values()))==33
    return keys


def noaa(raw):
    wanted=set(station_map().values())
    subset={}
    for r in csv.DictReader(io.StringIO(raw.decode('latin1'))):
        code=r['USAF']
        if not (r['CTRY']=='BG' and r['WBAN']=='99999' and code.isdigit() and code.endswith('0')):
            continue
        wmo=int(code)//10
        if wmo not in wanted or r['BEGIN']>'20080101' or r['END']<'20151231':
            continue
        assert wmo not in subset
        subset[wmo]=(float(r['LAT']),float(r['LON']))
    assert len(subset)==31 and wanted-set(subset)=={41936,41891}
    return subset


def noaa_digest(p):
    data=''.join(f'{w},{x:.6f},{y:.6f}\n' for w,(x,y) in sorted(p.items()))
    return H(data.encode('ascii')).hexdigest()


def locations(folder):
    m=station_map()
    pages=subprocess.check_output(['pdftotext','-layout','-f','8','-l','8',str((folder/'stations.pdf').resolve()),'-'])
    records=re.findall(rb'^ *\d{5} +(\d{5}) +.*? +(\d\d\.\d\d) +(\d\d\.\d\d) ',pages,re.M)
    vals={int(k):(float(x),float(y)) for k,x,y in records}
    assert len(records)==len(vals)==35 and set(m.values())<=set(vals)
    bmd={s:vals[w] for s,w in m.items()}
    aux=noaa((folder/'isd-history.csv').read_bytes())
    assert noaa_digest(aux)==(ROOT/'isd-selected.sha256').read_text().strip()
    isd={s:aux[w] for s,w in m.items() if w in aux}
    assert all(20<x<27 and 88<y<93 for x,y in list(bmd.values())+list(isd.values()))
    assert len(set(bmd.values()))==33 and len(set(isd.values()))==31
    unique={r['station'] for r in read(ROOT/'crosswalk.csv') if r['match']!='ambiguity'}
    return {'bmd':bmd,'unambiguous':{s:p for s,p in bmd.items() if s in unique},
            'common_bmd':{s:bmd[s] for s in isd},'common_isd':isd}


def rainfall(folder):
    raw=(folder/'rainfall.arff').read_text('ascii')
    header,records=raw.split('@data')
    assert re.findall(r'@attribute (\w+)',header)==['Year','Station','Month','Rainfall']
    assert re.findall(r'\{([^}]+)\}',header)==[','.join(station_map()),','.join(sorted(MONTHS))]
    rows=[(int(y),s,MONTHS.index(m)+1,int(z)) for y,s,m,z in csv.reader(io.StringIO(records.strip()))]
    assert len(rows)==16755 and all(1970<=y<=2016 and 0<=z<=3001 for y,s,m,z in rows)
    assert len(set(rows))==len(set(r[:3] for r in rows))==16736
    assert {s for y,s,m,z in rows}==set(station_map())
    return rows


def profile(folder,out):
    rows=rainfall(folder)
    byplace=collections.defaultdict(dict)
    repeats=collections.Counter(r[:3] for r in rows)
    for y,s,m,v in rows:
        byplace[y,s][m]=v
    diag=[]
    for y in range(1970,2017):
        a=[v for (yy,_),v in byplace.items() if yy==y]
        allrows=[v for yy,s,m,v in rows if yy==y]
        diag.append(dict(year=y,rows=len(allrows),stations=len(a),complete=sum(len(u)==12 for u in a),
            unique_keys=sum(map(len,a)),repeated_keys=sum(p>1 for k,p in repeats.items() if k[0]==y),
            zeros=allrows.count(0),eight_plus_zeros=sum(list(v.values()).count(0)>=8 for v in a),
            absent_keys=33*12-sum(map(len,a))))
    assert all(r['rows']==r['unique_keys']==r['complete']*12==396 for r in diag if 2008<=r['year']<=2015)
    assert diag[-1]['rows']==diag[-1]['unique_keys']==384
    assert {s for s in station_map() if (2016,s) not in byplace}=={'Jessore'}
    dump(out/'source.csv',diag)
    print('Rows, distinct station-year-month keys and years',len(rows),len(repeats),len(diag))
    print('Zero and missing-key diagnostics',sum(r['zeros'] for r in diag),sum(r['absent_keys'] for r in diag))
    return rows
