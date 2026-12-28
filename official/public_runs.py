# Copyright 2026 Ran Baixin. SPDX-License-Identifier: Apache-2.0
# Developed with OpenAI Codex (GPT-6).
"""Reconcile public descriptions, predictions and evaluator records without credentials."""
import json,sys,hashlib,math
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
from collections import Counter
import numpy as np
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
import run_check as rc
def load(p):return json.loads(p.read_bytes())
B='https://www.openml.org/api/v1/json/'
def get(url):
    p=urlsplit(url)
    assert p.scheme=='https' and p.netloc in ('www.openml.org','openml.org') and not p.query and not p.fragment
    req=Request(url,headers={'User-Agent':'Group evaluation results audit, public endpoints only','Cache-Control':'no-cache'})
    with urlopen(req,timeout=90) as r:
        raw=r.read(18000000)
        assert r.status==200 and len(raw)<18000000 and urlsplit(r.url).scheme=='https'
        return raw
def endpoints(tag,rid):
    return {'run':B+'run/'+str(rid),'score':B+'evaluation/list/function/'+rc.ID[tag][3]+'/run/'+str(rid)}
def evaluations(r):
    return {p['name']:float(p['value']) for p in r['output_data'].get('evaluation',[]) if 'value' in p and 'fold' not in p}
def description(tag,key,rid,payload,score_json):
    tid,did,n,metric=rc.ID[tag]
    r=json.loads(payload)['run']
    assert str(rid)==r['run_id'] and r['uploader']=='60176' and r['uploader_name']=='Ran Baixin'
    assert int(r['task_id'])==tid and int(r['input_data']['dataset']['did'])==did
    assert not r.get('error_message') and not r.get('error')
    assert 'Codex' in r['setup_string'] and rc.tagname(tag,key) in r['tag']
    groups=rc.config(tag,key,[(v['name'],v.get('value','')) for v in r['parameter_setting']],r['flow_name'])
    scores=evaluations(r)
    entry,=json.loads(score_json)['evaluations']['evaluation']
    assert all(int(entry[k])==int(r[k]) for k in ('run_id','task_id','flow_id','setup_id'))
    assert entry['function']==metric and abs(scores[metric]-float(entry['value']))<1e-11
    links=endpoints(tag,rid)
    links.update({q['name']:q['url'] for q in r['output_data']['file']})
    assert set(links)=={'run','score','description','predictions'}
    return dict(tag=tag,key=key,run_id=int(rid),task=tid,dataset=did,uploader_id=60176,author='Ran Baixin',
                flow_id=int(r['flow_id']),setup_id=int(r['setup_id']),run_url='https://www.openml.org/r/'+str(rid),
                selected=groups,evaluated=True,metric=metric,value=float(entry['value']),n=n,
                upload_time=entry['upload_time'],links=links)
def verify(info,payload,xml,raw):
    tag,key=info['tag'],info['key']
    r=json.loads(payload)['run']
    doc=ET.fromstring(xml)
    for k in ('task_id','flow_id','run_details'):assert doc.findtext('{*}'+k)==r[k]
    shared={}
    sx=doc.findtext('{*}setup_string')
    assert sx==r["setup_string"] and r["run_details"]==rc.details(tag,key)
    assert rc.check_doc(tag,key,xml,r['flow_name'])==info['selected']
    params=Counter(tuple(v.findtext('{*}'+k) for k in ('name','value','component')) for v in doc.findall('{*}parameter_setting'))
    assert params==Counter((p['name'],p.get('value',''),p['component']) for p in r['parameter_setting'])
    a=rc.arff(tag,raw)
    def compute(v):
        return rc.metrics(tag,v)
    parts=[compute(a[a[:,1]==j]) for j in range(10)]
    pooled=compute(a)
    assert pooled['n']==info['n']
    scores=evaluations(r)
    fields={'mean_absolute_error':'mae','root_mean_squared_error':'rmse'}
    assert info['metric'] in scores
    match={}
    for k,v in fields.items():
        if k not in scores:continue
        targets={'pooled':pooled[v],'mean_of_folds':float(np.mean([row[v] for row in parts])),
                 'weighted_mean_of_folds':float(sum(row[v]*row['n'] for row in parts)/pooled['n'])}
        agreements=[name for name,val in targets.items() if math.isclose(val,scores[k],rel_tol=1e-9,abs_tol=1e-10)]
        assert agreements,(k,scores[k],targets)
        reported=[p for p in r['output_data']['evaluation'] if p['name']==k and 'fold' in p and 'value' in p]
        if reported:
            assert sorted(int(q['fold']) for q in reported)==list(range(10))
            for q in reported:
                assert math.isclose(float(q['value']),parts[int(q['fold'])][v],rel_tol=1e-9,abs_tol=1e-10)
        match[k]=dict(score=scores[k],consistent_with=agreements,available_folds=len(reported),**targets)
    return dict(**shared,checks=match,pooled=pooled,sha256={k:hashlib.sha256(v).hexdigest() for k,v in [('description',xml),('predictions',raw)]})
def check(entry):
    tag=entry['tag'];key=entry['key'];rid=entry['run_id']
    links=endpoints(tag,rid)
    payload=get(links['run'])
    d=description(tag,key,rid,payload,get(links['score']))
    z=verify(d,payload,get(d['links']['description']),get(d['links']['predictions']))
    assert {**d,**z}==entry
    print('Verified',rid,d['task'],tag,key,d['metric'],d['value'],flush=True)
if __name__=='__main__':
    assert __debug__
    entries=load(R/'runs.json')
    assert len({e['run_id'] for e in entries})==len({(e['task'],e['setup_id']) for e in entries})==len(entries)==3
    for entry in entries:check(entry)
