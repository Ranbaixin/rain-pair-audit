"""Deterministic local display from aggregate tables. Native radio inputs and CSS only."""
import csv
from pathlib import Path
import sys
from html import escape
from itertools import product

NAMES={"29":"Finistère","67":"Bas-Rhin","74":"Haute-Savoie","83":"Var","974":"La Réunion"}
DATES={"2020":"2021–24","2015":"2016–19","2010":"2011–14"}
WHAT={"all":"All pairs","mutual":"Mutual neighbours"}
RUNS={"same":"Same month","prior":"12 months earlier","rolling":"Earlier network","swap":"Third station"}
LEGEND={
    "same":"Each estimate can use observations from the same month. The matched panel fixes the eligible stations.",
    "prior":"Use the previous year’s same calendar month on the matched panel. The roster reflects full-window availability.",
    "rolling":"Construct the entire donor network twelve months earlier. Restrict scoring to targets with a current observation and matching catalog location.",
    "swap":"Drop the same third site from each separate estimate, then average over every such site. Point errors agree for all pairs, with no such guarantee for a subgroup."
}

CSS="""
*{box-sizing:border-box}
body{margin:0;background:#fbf9f3;color:#182d3a;font:16px/1.4 system-ui,sans-serif;font-variant-numeric:tabular-nums}
main{max-width:1060px;margin:auto;padding:clamp(1rem,4vw,3.5rem)}
h1{font:normal clamp(2.1rem,5.2vw,4rem)/1.05 Georgia,serif;margin:1rem 0;letter-spacing:-.04em}
h2{font:normal 1.6rem Georgia,serif}
header{border-top:3px solid #193b4c;padding-top:1.2rem}
small,.meta{font-size:.81rem;line-height:1.35;color:#516775}
.meta{font-weight:bold;text-transform:uppercase;letter-spacing:.09em}
p{max-width:54rem;margin:.6rem 0 1.2rem}
input{position:absolute;opacity:0;width:1px;height:1px}
label{display:inline-block;border:1px solid #b5c6c5;color:#314f58;background:white;padding:.44rem .78rem;margin:.15rem .1rem .15rem 0;cursor:pointer;font-size:.9rem;border-radius:.22rem}
label:hover{background:#e7f3f2}
input:focus-visible+label{outline:3px solid #ba5b15;outline-offset:2px}
input:checked+label{color:white;background:#134958;border-color:#134958}
h3{font-size:.76rem;color:#5d6d70;margin:.65rem 0 .12rem;letter-spacing:.03em}
section{display:none;padding-top:.5rem}
.table{overflow:auto;background:white;border:1px solid #c9d6d5;border-radius:.28rem}
table{border-collapse:collapse;width:100%;font-size:.9rem}
th,td{white-space:nowrap;text-align:right;padding:.57rem .65rem;border-bottom:1px solid #e5ebe9}
th:first-child,td:first-child{text-align:left}
thead{background:#eff4f2}
tr:last-child td{border:0}
.best{color:#005b54;font-weight:700}
.ruler{display:grid;grid-template-columns:7.4rem 1fr 5rem;align-items:center;gap:.6rem;font-size:.9rem;margin:.5rem 0}
.ruler strong{text-align:right}
.bar{height:1rem;background:#e3e9e4}
.bar i{display:block;height:100%;background:#247e7b}
footer{padding-top:1rem;margin-top:2rem;border-top:1px solid #94a6a5}
@media(max-width:520px){.ruler{font-size:.8rem;grid-template-columns:5.6rem 1fr 4rem}.meta{font-size:.71rem}}
"""

def load(root,b,file):
    with (root/b/(file+".csv")).open(encoding="utf8",newline="") as f:
        return list(csv.DictReader(f))


def select(data,b,group,run):
    file=dict(same="scores",prior="scores",rolling="rolling",swap="exchange")[run]
    selected=[]
    for r in data[b,file]:
        if r["check"]!="original" or r["stratum"]!=group:
            continue
        if r.get("network","full")!="full" or r.get("model","inverse4")!="inverse4":
            continue
        if r.get("timing","current")!=("previous" if run=="prior" else "current"):
            continue
        selected.append(r)
    assert [r["department"] for r in selected]==list(NAMES)
    return selected


def panel(data,b,group,run):
    key="v"+b+group+run
    title=" · ".join([DATES[b],WHAT[group],RUNS[run]])
    left="Exchange" if run=="swap" else "Separate"
    html=[f'<section id="{key}"><h2>{title}</h2><p>{escape(LEGEND[run])}</p>',
          f'<h3>Joint advantage in correct ordering, percentage points over {left.lower()} estimates</h3>']
    rows=select(data,b,group,run)
    for r in rows:
        gain=-100*float(r["delta_order"])
        assert 0<=gain<=30
        html.append(f'<div class="ruler"><span>{NAMES[r["department"]]}</span>'
                    f'<span class="bar"><i style="width:{gain/30*100:.6f}%"></i></span>'
                    f'<strong>+{gain:.2f}</strong></div>')
    html+=['<p><small>Each bar runs from 0 to 30 points. Bold numbers in the table indicate a better score at the displayed precision.</small></p>',
           '<div class="table"><table><thead><tr><th>Department</th><th>Unequal</th><th colspan="2">MAE · mm</th>'
           '<th colspan="2">Order · %</th><th colspan="2">Selection loss · mm</th></tr>',
           '<tr><th></th><th>Pair-months</th>'+f'<th>{left}</th><th>Joint</th>'*3+'</tr></thead><tbody>']
    for r in rows:
        num,rem=divmod(int(r["strict"]),int(r.get("multiplicity",1)))
        assert rem==0
        html.append(f'<tr><td>{NAMES[r["department"]]}</td><td>{num:,}</td>')
        for metric in ("mae","order","loss"):
            pair=[float(f'{float(r[k+"_"+metric])*(100 if metric=="order" else 1):.2f}') for k in ("first","joint")]
            for j,v in enumerate(pair):
                better=v>pair[1-j] if metric=="order" else v<pair[1-j]
                css=' class="best"' if better else ""
                html.append(f'<td{css}>{v:.2f}</td>')
        html.append('</tr>')
    html.append('</tbody></table></div></section>')
    return "\n".join(html)


def render(root):
    data={(b,f):load(root,b,f) for b in DATES for f in ("scores","rolling","exchange")}
    html=['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">',
          '<title>Two missing precipitation stations</title><style>',CSS]
    combos=list(product(DATES,WHAT,RUNS))
    for b,g,a in combos:
        html.append(f'#p{b}:checked~#g{g}:checked~#a{a}:checked~#v{b}{g}{a}'+'{display:block}')
    html+=['</style><main><header><div class="meta">B23 · Independent replication in France</div>',
           '<h1>Which station received more precipitation?</h1>',
           '<p>Two estimates can be more accurate individually yet worse as a pair. Compare predictions that hide each station separately with predictions that hide both. Each estimate uses its four closest available neighbours.</p></header>']
    for k,legend,items in (("p","Target years",DATES),("g","Station pairs",WHAT),("a","Information available",RUNS)):
        html.append(f'<h3>{legend}</h3>')
        for ix,(v,label) in enumerate(items.items()):
            selected=" checked" if ix==0 else ""
            html.append(f'<input type="radio" name="{k}" id="{k}{v}"{selected}><label for="{k}{v}">{label}</label>')
    html.extend(panel(data,*combo) for combo in combos)
    html+=['<footer><small>Mutual pairs can each use the other station when estimated separately. Correct ordering excludes equal observations and credits predicted ties by half. MAE averages the two absolute errors. Selection loss measures how much more precipitation was recorded when the wetter site was mistakenly selected as the drier one. Each pair-month counts once for both of these losses. The comparisons reuse stations and dates.</small>',
           '<p><small>Source · Météo-France monthly observations, Open Licence 2.0. Catalog updates 2 November and 2 December 2026. Analysis and figure by Ran Baixin with OpenAI Codex, 2026. See the accompanying report for dated site checks and limits.</small></p></footer></main></html>']
    return "\n".join(html)+"\n"


if __name__=="__main__":
    with Path(sys.argv[2]).open("x",encoding="utf8",newline="") as out:
        out.write(render(Path(sys.argv[1])))
