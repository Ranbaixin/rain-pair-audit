# SPDX-License-Identifier: Apache-2.0
"""Self-contained three-way comparison. All visual data come from aggregates."""
from pathlib import Path
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from source import read


def render(root):
    table={}
    def index(r):
        return '|'.join([r['phase'],r['method'],r['timing'],r['group']])
    def metrics(r):
        return [float(r['mae']),float(r['order'])*100,float(r['shortfall'])]
    for phase in ('pilot','later','roster'):
        for r in read(root/phase/'scores.csv'):
            if r['network']=='bmd' and r['group'] in ('all','both','near') and r['method']!='matched':
                entry=table.setdefault(index(r),{'n':int(r['n']),'strict':int(r['strict'])})
                entry[r['mode']]=metrics(r)
    for r in read(root/'followup'/'exchange.csv'):
        if r['mode']=='third':
            if r['group']=='mutual':
                r['group']='both'
            entry=table[index(r)]
            assert int(r['strict'])==entry['strict']*int(r['multiple'])
            entry['third']=metrics(r)
    assert len(table)==72 and all(set(row)=={'n','strict','separate','joint','third'} for row in table.values())
    return HTML.replace('@@DATA@@',json.dumps(table,separators=(',',':')))


HTML="""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>When two stations are missing</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f6f5ef;color:#142531;font:16px/1.55 system-ui,sans-serif}
main{max-width:1080px;padding:28px 5vw 46px;margin:auto}.cap{text-transform:uppercase;letter-spacing:.12em;font-size:.74em;font-weight:700;color:#38617c}
h1,h2{font-family:Georgia,serif;font-weight:500;line-height:1.18}h1{font-size:clamp(2.4em,5vw,3.8em);margin:10px 0}h2{font-size:1.6rem;margin:9px 0 4px}
p{max-width:84ch}.small{font-size:.88rem;color:#475d6a}.controls{display:flex;flex-wrap:wrap;gap:8px 16px;margin:18px 0;padding-top:14px;border-top:1px solid #617685}
label{display:flex;flex-direction:column;font-size:.88rem;font-weight:600}select{background:white;padding:6px;border-radius:4px;font:inherit;color:inherit;border:1px solid #83939c}
.setup{display:grid;grid-template-columns:repeat(3,1fr);gap:17px;margin:20px 0}
.setup article{background:white;padding:8px 13px 12px;font-size:.88rem;border-top:4px solid var(--c)}
.setup b{display:block;margin-bottom:4px;font-size:1rem}.setup span{display:block;font-weight:600;color:var(--c);margin:4px 0}
.charts{display:grid;grid-template-columns:1fr 1fr;gap:8px 28px}
section{padding:10px 0 13px;border-top:1px solid #acb9bf}.line{display:grid;grid-template-columns:86px 1fr 78px;align-items:center;gap:8px;margin-top:14px;font-size:.91em}
.track{background:#e0e5e6;height:16px;position:relative}.bar{height:100%}.axis{height:22px;border-left:1px dashed #21343c;position:absolute;left:50%;top:-3px}
.num{text-align:right;font-variant-numeric:tabular-nums}.insight{margin-top:20px;padding:18px;background:#e1ebe9;border-left:4px solid #267267;font-weight:550}
footer{border-top:1px solid #abbdbb;margin-top:24px;padding-top:16px;color:#50636c;font-size:.84rem}
@media(max-width:720px){.setup,.charts{grid-template-columns:1fr}.setup{gap:9px}main{padding:18px 13px}}
</style><main>
<div class="cap">B23 · Bangladesh · Monthly rainfall</div><h1>When two stations are missing</h1>
<p>A pair of predictions can agree on individual error yet differ on which station is wetter. Choose an observation period and a rule for combining nearby gauges. The same station pairs and dates enter each comparison.</p>
<div class="controls">
<label>Period<select id="phase"><option value="later">2012–15</option><option value="pilot">2009–11</option><option value="roster">2016 · 32 stations</option></select></label>
<label>Rule<select id="method"><option value="idw4">4 inverse-distance²</option><option value="idw8">8 inverse-distance²</option><option value="mean4">4 equal weights</option><option value="nearest">Nearest station</option></select></label>
<label>Available readings<select id="timing"><option value="same">Same month</option><option value="previous">One year earlier</option></select></label>
<label>Pairs<select id="group"><option value="all">All pairs</option><option value="both">Mutual neighbors</option><option value="near">Within 100 km</option></select></label>
</div>
<div class="setup"><article style="--c:#a0512b"><b>Separate</b><span>Hide A &nbsp; / &nbsp; Hide B</span>Each prediction may use a reading from its partner station.</article>
<article style="--c:#4e639a"><b>Third site</b><span>Hide A, Z &nbsp; / &nbsp; Hide B, Z</span>Omit an extra station Z from both donor sets. Average over every possible Z.</article>
<article style="--c:#136f65"><b>Joint</b><span>Hide A, B &nbsp; / &nbsp; Hide A, B</span>Both predictions use the same eligible network without either target station.</article></div>
<p id="summary" class="small"></p>
<div class="charts"><section id="mae"></section><section id="order"></section></div><section id="loss"></section>
<div class="insight" id="note" aria-live="polite"></div>
<p class="small">Order credit is one for a correct comparison and half for a tie, excluding equal observations. The shortfall averages the observed gap when the lower value is selected and half the gap for a predicted tie. Errors and shortfalls use the source's numerical rainfall scale. Mutual neighbors each appear among the other's nearest eligible gauges under separate omission.</p>
<footer>Retrospective comparisons on OpenML data 41539. Station labels mapped to approximate locations using the BMD station table. These spatial controls are separate from the official task. Ran Baixin with OpenAI Codex · CC BY 4.0</footer>
</main><script>
const data=@@DATA@@
const el=x=>document.getElementById(x)
const groups=['separate','third','joint']
const colors=['#a0512b','#4e639a','#136f65']
const labels=['Separate','Third site','Joint']
const fmt=x=>(x>0?'+':'')+x.toFixed(2)
function plot(title,caption,idx,r){
 const max=idx===1?100:1.05*Math.max(...groups.map(k=>r[k][idx]))
 let html='<h2>'+title+'</h2><div class="small">'+caption+'</div>'
 groups.forEach((g,i)=>{
   let v=r[g][idx]
   html+='<div class="line"><span>'+labels[i]+'</span><div class="track"><div class="bar" style="width:'+(100*v/max)+'%;background:'+colors[i]+'"></div>'+(idx===1?'<div class="axis"></div>':'')+'</div><b class="num">'+v.toFixed(2)+(idx===1?'%':'')+'</b></div>'
 })
 return html
}
function draw(){
 const key=['phase','method','timing','group'].map(k=>el(k).value).join('|')
 const r=data[key]
 el('summary').textContent=r.n.toLocaleString('en')+' pair-months · '+r.strict.toLocaleString('en')+' with unequal observations · all three rules use the same number of readings per prediction.'
 el('mae').innerHTML=plot('Point MAE','Lower is better',0,r)
 el('order').innerHTML=plot('Correct ordering','Higher is better · reference at 50%',1,r)
 el('loss').innerHTML=plot('Shortfall from choosing the lower value','Lower is better',2,r)
 let note=(el('group').value==='all'?'With every pair included, the third-site and joint rules have identical distributions of single-site predictions.':'Restricting the pairs removes the guarantee of identical single-site predictions for the third-site and joint rules.')
 el('note').textContent=note+' Third-site minus joint ordering is '+fmt(r.third[1]-r.joint[1])+' percentage points. The change in mean shortfall is '+fmt(r.third[2]-r.joint[2])+'.'
}
for(const id of ['phase','method','timing','group'])el(id).addEventListener('input',draw)
draw()
</script></html>
"""


if __name__=='__main__':
    root=Path(__file__).resolve().parent
    with (root/'comparison.html').open('x',encoding='utf8') as f:
        f.write(render(root/'results'))
