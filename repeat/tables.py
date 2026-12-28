"""Aggregate identities and negative controls. Standard library only."""
from itertools import permutations
from math import isclose
from html.parser import HTMLParser
from pathlib import Path
import re
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from source import BLOCKS, REGIONS, HERE, read, digest
from visual import render

ROOT=HERE/"results"


def close(x,y):
    assert isclose(float(x),float(y),abs_tol=2e-9,rel_tol=2e-12),(x,y)


def match(rows,**where):
    return [r for r in rows if all(r[k]==str(v) for k,v in where.items())]


def single(rows,**where):
    row,=match(rows,**where)
    return row


def stage():
    ordered=read(HERE/"stages.csv")
    before=""
    for row in ordered:
        assert row["local_utc"]>=before
        before=row["local_utc"]
        assert digest(HERE/row["path"])==row["sha256"],row["path"]
    print("Verified local checkpoints",len(ordered))


def finite():
    # Single-site equality does not require a linear rule.
    data=(0,1,2,4,8,16,32,64)
    sites=set(range(len(data)))
    def rule(i,j):
        kept=sorted(sites-{i,j},key=lambda s:(abs(s-i),s))
        return (data[kept[0]]+2*data[kept[1]]+data[kept[3]])**2
    for i in sites:
        a=[rule(i,j) for j,z in permutations(sites-{i},2)]
        b=[rule(i,z) for j,z in permutations(sites-{i},2)]
        assert sorted(a)==sorted(b)
    for i,j,z in permutations(sites,3):
        a=sum(data[k] for k in sites-{i,z})
        b=sum(data[k] for k in sites-{j,z})
        assert a-b==data[j]-data[i]


def inspect_scores(rows):
    for r in rows:
        n,strict=int(r["n"]),int(r["strict"])
        assert 0<=strict<=n
        for name in ("first","joint"):
            ties,st,wins=[int(r[name+"_"+k]) for k in ("ties","strict_ties","wins")]
            assert 0<=st<=ties<=n and 0<=wins<=strict-st and ties-st<=n-strict
            order=r[name+"_order"]
            if strict:
                close(order,(wins+0.5*st)/strict)
            else:
                assert not order
            for k in ("mae","loss"):
                assert (n and float(r[name+"_"+k])>=0) or (n==0 and not r[name+"_"+k])
        for k in ("mae","loss","order"):
            diff=r["delta_"+k]
            if r["joint_"+k]:
                close(diff,float(r["first_"+k])-float(r["joint_"+k]))
                if r.get("stratum")=="neither":
                    close(diff,0)
            else:
                assert not diff


class Elements(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids=set()
        self.selected=[]
        self.labels=[]
        self.tables=0

    def handle_starttag(self, tag, attrs):
        state=dict(attrs)
        if "id" in state:
            assert state["id"] not in self.ids
            self.ids.add(state["id"])
        if tag=="input" and "checked" in state:
            self.selected.append(state["id"])
        if tag=="label":
            self.labels.append(state["for"])
        self.tables+=tag=="table"
        assert tag not in ("script","iframe","link","img") and "href" not in state


def display():
    text=(HERE/"comparison.html").read_text(encoding="utf8")
    assert text==render(ROOT)
    parsed=Elements()
    parsed.feed(text)
    assert parsed.selected==["p2020","gall","asame"]
    assert len(parsed.labels)==9 and set(parsed.labels)<=parsed.ids and parsed.tables==24
    selectors=re.findall(r"#p(\d+):checked~#g([a-z]+):checked~#a([a-z]+):checked~#v(\d+[a-z]+)",text)
    assert len(set(selectors))==24 and len(parsed.ids)==33
    for b,g,a,panel in selectors:
        assert panel==b+g+a and {"p"+b,"g"+g,"a"+a,"v"+panel}<=parsed.ids
    assert text.count('class="ruler"')==120
    print("All 24 views match aggregate rows and native HTML selectors")


def checks():
    tables={p.relative_to(ROOT).with_suffix("").as_posix():read(p) for p in ROOT.glob("*/*.csv")}
    assert len(tables)==25 and sum(map(len,tables.values()))==1962
    for path,rows in tables.items():
        if "delta_mae" in rows[0]:
            inspect_scores(rows)
        if path.endswith("/network"):
            for r in rows:
                n,m,u,v=map(int,[r["sites"],r["mutual"],r["one"],r["neither"]])
                assert 2*m+u==4*n and m+u+v==n*(n-1)//2
    decisions=[]
    for block in BLOCKS:
        scores=tables[str(block)+"/scores"]
        inventory=tables[str(block)+"/inventory"]
        for d in REGIONS:
            roster=single(inventory,department=d,check="original")
            assert int(roster["roster"])>=10 and int(roster["equal_vectors"])==0
            assert int(roster["duplicate_rows"])==0
            for season in ("current","previous"):
                for g in ("all","mutual"):
                    search=dict(department=d,network="full",timing=season,check="original",stratum=g)
                    r=single(scores,**search,model="inverse4")
                    e=single(tables[f"{block}/exchange"],**search)
                    n=int(r["sites"])
                    assert n==int(roster["roster"]) and int(e["multiplicity"])==n-2
                    assert int(e["n"])==(n-2)*int(r["n"])
                    assert int(e["strict"])==(n-2)*int(r["strict"])
                    if g=="all":
                        assert int(r["n"])==24*n*(n-1)
                        close(e["delta_mae"],0)
                    for k in ("mae","order","loss"):
                        close(e["joint_"+k],r["joint_"+k])
                    years=match(tables[f"{block}/years"],**search)
                    assert [int(t["year"]) for t in years]==list(range(block+1,block+5))
                    assert sum(int(t["strict"]) for t in years)==int(r["strict"])
                    for k in ("mae","order","loss"):
                        denom="strict" if k=="order" else "n"
                        close(r["delta_"+k],sum(float(t["delta_"+k])*int(t[denom]) for t in years)/int(r[denom]))
                    if season=="current":
                        success=float(r["delta_order"])<0 and float(r["delta_mae"])<0
                        decisions.append((block,d,g,success))
                        for k in ("order","loss"):
                            c=single(tables["extensions/calendar"],department=d,start=block,stratum=g,metric=k)
                            sign=1 if k=="loss" else -1
                            close(c["aligned"],sign*float(r["delta_"+k]))
                            a,b,z,m=map(float,[c["aligned"],c["all_mean"],c["covariance"],c["different_mean"]])
                            close(a,b+z)
                            close(m,b-z/3)
                            assert float(c["min_9"])<=m<=float(c["max_9"])
            coverage=single(tables["dated/coverage"],department=d,start=block)
            assert sum(int(coverage[x]) for x in ["coordinate","multiple","gap","altitude","accepted","unresolved"])==int(roster["roster"])
            geo=single(tables["extensions/changes"],department=d,start=block)
            assert int(geo["retained"])+int(geo["changed"])==int(geo["edges"])
            assert sum(int(geo[x]) for x in ("to_1m","to_10m","to_100m","to_1km","over_1km"))==int(geo["sites"])
    for g in ("all","mutual"):
        bit=[int(flag) for b,d,name,flag in decisions if b==2020 and g==name]
        print(g,"strict joint directions",sum(bit),"of",len(bit),"departments")
        assert len(bit)==sum(bit)==5
        assert sum(flag for b,d,name,flag in decisions if name==g)==14
    print("25 result tables and 1,962 rows passed consistency checks")


def verify():
    assert __debug__, "Assertions must be enabled"
    stage()
    finite()
    checks()
    display()


if __name__=="__main__":
    verify()
