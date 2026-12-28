"""Paired scores. The independent program audit.py shares no routines with this file."""
from collections import defaultdict
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from source import REGIONS, BLOCKS, records, schedule, cohort, distinct, emit

MODELS = {"inverse4":(4,2), "nearest":(1,0), "mean4":(4,0), "inverse8":(8,2)}
OFFSETS = {"current":0, "previous":100}
TOL = 1e-9


class Network:
    """Positions are in decimal degrees, rows in increasing public code order."""
    def __init__(self, sites):
        self.names = sorted(sites)
        coords = np.asarray([sites[k][:3] for k in self.names], dtype=float)
        x, y = np.radians(coords[:, :2]).T
        s = np.sin((x[:,None] - x) / 2)**2 + np.outer(np.cos(x), np.cos(x))*np.sin((y[:,None] - y) / 2)**2
        dist = 12742*np.arcsin(np.sqrt(np.clip(s, 0, 1)))
        np.fill_diagonal(dist, np.inf)
        assert np.all(dist > 0)
        self.dist = dist
        self.order = np.argsort(dist, axis=1, kind="stable")[:, :-1]
        self.alt = coords[:, 2]
        self.n = len(self.names)

    def graph(self, k):
        uses = np.zeros((self.n, self.n), dtype=bool)
        uses[np.arange(self.n)[:,None], self.order[:,:k]] = True
        assert np.all(uses.sum(axis=1)==k) and not np.diag(uses).any()
        return uses

    def predictions(self, x, model):
        """x has shape (site, date). Omit self, then optionally one extra donor."""
        k, power = MODELS[model]
        assert self.n >= k + 2 and len(x) == self.n
        first = self.order[:, :k+1]
        focal = np.arange(self.n)[:,None]
        def predict(idx):
            weight = self.dist[focal, idx] ** -power
            weight /= weight.sum(axis=1, keepdims=True)
            return (x[idx] * weight[:, :, None]).sum(axis=1)
        solo = predict(first[:,:k])
        omit = np.repeat(solo[:,None,:], self.n, axis=1)
        for r in range(k):
            omit[np.arange(self.n), first[:,r], :] = predict(np.delete(first, r, axis=1))
        return solo, omit

    def groups(self, model, scoreable=None):
        k, _ = MODELS[model]
        uses = self.graph(k)
        i, j = np.triu_indices(self.n, 1)
        if scoreable is not None:
            take = scoreable[i] & scoreable[j]
            i,j = i[take],j[take]
        a,b = uses[i,j],uses[j,i]
        out = {"all":np.ones(len(i), dtype=bool), "mutual":a&b, "one":a^b, "neither":~(a|b),
               "near10":self.dist[i,j] <= 10, "high250":np.abs(self.alt[i]-self.alt[j]) >= 250}
        return i, j, out


def totals(truth1, truth2, a, b, c, d):
    """Return counts and sums. a,b are separate or exchanged. c,d share an omission."""
    delta = truth1 - truth2
    strict = delta != 0
    def single(left, right):
        diff = left - right
        tie = np.abs(diff) <= TOL
        wins = (diff * delta > 0) & ~tie
        loss = np.abs(delta) * np.where(wins,0,np.where(tie,0.5,1))
        ae = 0.5*(np.abs(left - truth1) + np.abs(right - truth2))
        return [tie.sum(), (tie & strict).sum(), wins.sum(), ae.sum(), loss.sum()]
    return np.array([delta.size, strict.sum(), *single(a,b), *single(c,d)], dtype=np.float64)


def pack(values, **labels):
    n, strict = map(int, values[:2])
    out = dict(**labels,n=n,strict=strict)
    # Here first means separate or exchange depending on the design.
    for name, start in (("first",2), ("joint",7)):
        ties, tied, wins, ae, loss = values[start:start+5]
        assert 0 <= tied <= ties <= n and 0 <= wins <= strict-tied
        out.update({f"{name}_ties":int(ties), f"{name}_strict_ties":int(tied),
                    f"{name}_wins":int(wins), f"{name}_mae":ae/n if n else "",
                    f"{name}_order":(wins+0.5*tied)/strict if strict else "",
                    f"{name}_loss":loss/n if n else ""})
    for metric in ("mae","order","loss"):
        x,y = out["first_"+metric],out["joint_"+metric]
        out["delta_"+metric] = x-y if x != "" else ""
    return {k:(format(x,".15g") if isinstance(x, (float,np.floating)) else x) for k,x in out.items()}


def quarter(keys, sites):
    parts=[]
    whole=sorted(keys, key=lambda z:(sites[z][1],z))
    for half in (whole[:len(keys)//2], whole[len(keys)//2:]):
        arr=sorted(half, key=lambda z:(sites[z][0],z))
        parts.extend([arr[:len(arr)//2], arr[len(arr)//2:]])
    assert sorted(sum(parts,[])) == sorted(keys)
    return parts


def study_pair(graph, observed, x, model, attrs, tables, extra):
    i, j, groups = graph.groups(model)
    first,joint = graph.predictions(x, model)
    def compute(mask, span=slice(None)):
        p,r=i[mask],j[mask]
        return totals(observed[p,span],observed[r,span],first[p,span],first[r,span],
                      joint[p,r,span],joint[r,p,span])
    available = list(groups) if extra else ["all","mutual","one","neither"]
    summaries={}
    for name in available:
        value=compute(groups[name])
        summaries[name]=value
        tables["scores"].append(pack(value, **attrs, model=model, stratum=name))
    assert np.array_equal(summaries["neither"][2:7], summaries["neither"][7:])
    np.testing.assert_allclose(sum(summaries[g] for g in ("mutual","one","neither")),summaries["all"])
    if not extra:
        return
    for pos in range(4):
        for name in ("all","mutual"):
            a=compute(groups[name], slice(pos*12,pos*12+12))
            tables["years"].append(pack(a, **attrs, year=attrs["start"]+pos+1, stratum=name))
    # Enumerate all additional omissions. Each assignment weighs equally.
    for name in ("all","mutual"):
        vals=np.zeros(12)
        for z in range(graph.n):
            use = groups[name] & (i!=z) & (j!=z)
            p,r = i[use], j[use]
            vals += totals(observed[p], observed[r], joint[p,z], joint[r,z],
                           joint[p,r], joint[r,p])
        base = summaries[name]*(graph.n-2)
        np.testing.assert_allclose(vals[[0,1,7,8,9,10,11]],base[[0,1,7,8,9,10,11]],rtol=1e-12)
        if name=="all":
            assert abs(vals[5]-vals[10])<=1e-11*max(vals[5],1)
        tables["exchange"].append(pack(vals, **attrs, stratum=name, multiplicity=graph.n-2))


def fixed(tables, region, block, check, keys, bydate):
    if len(keys)<10:
        return
    support=schedule(block)
    test=support[12:]
    site={i:bydate[support[0]][i] for i in keys}
    masks=[("full", keys)]
    if check=="original":
        masks.extend((f"omit_{j}", [i for i in keys if i not in lost])
                     for j,lost in enumerate(quarter(keys,site),1))
    for mask, names in masks:
        if len(names)<6:
            continue
        graph=Network({i:site[i] for i in names})
        assert graph.names==names
        graph4=graph.graph(4)
        mutual = int((graph4 & graph4.T).sum()//2)
        oneway = int((graph4 ^ graph4.T).sum()//2)
        assert mutual*2 + oneway == 4*graph.n
        dist4 = graph.dist[np.arange(graph.n),graph.order[:,3]]
        params=dict(department=region, start=block, check=check, network=mask, sites=len(names))
        tables["network"].append(dict(**params, mutual=mutual, one=oneway, neither=graph.n*(graph.n-1)//2-mutual-oneway,
                                      min_km=graph.dist.min(), median_fourth_km=np.median(dist4),
                                      alt_span_m=np.ptp(graph.alt)))
        def matrix(lag):
            return np.asarray([[bydate[t-lag][code][3] for t in test] for code in graph.names],dtype=float)
        y=matrix(0)
        allrules=(mask=="full" and check=="original")
        for timing,lag in OFFSETS.items():
            x=matrix(lag)
            for model in (list(MODELS) if allrules else ["inverse4"]):
                study_pair(graph,y,x,model,dict(**params,timing=timing),tables,allrules and model=="inverse4")


def rolling(tables, region, block, check, bydate):
    total={"all":np.zeros(12), "mutual":np.zeros(12)}
    counts=[]
    for t in schedule(block)[12:]:
        # The historical donor graph and every prediction are computed before the current check.
        past=distinct(bydate[t-100])
        if len(past)<10:
            continue
        graph=Network(past)
        x=np.asarray([[past[code][3]] for code in graph.names],dtype=float)
        a,b=graph.predictions(x, "inverse4")
        now=bydate[t]
        ok=np.array([code in now and now[code][:3]==past[code][:3] for code in graph.names])
        if ok.sum()<2:
            continue
        target=np.array([now[code][3] if eligible else np.nan
                         for code,eligible in zip(graph.names,ok)])
        p,r,groups=graph.groups("inverse4",ok)
        counts.append((graph.n,int(ok.sum())))
        for name, acc in total.items():
            i,j = p[groups[name]],r[groups[name]]
            acc += totals(target[i],target[j],a[i,0],a[j,0],b[i,j,0],b[j,i,0])
    if counts:
        for name, acc in total.items():
            tables["rolling"].append(pack(acc,department=region,start=block,check=check,
                stratum=name,months=len(counts),minimum_past=min(x for x,y in counts),
                maximum_past=max(x for x,y in counts),past_readings=sum(x for x,y in counts),
                opportunities=sum(y for x,y in counts)))


def main(root, output, block):
    assert block in BLOCKS
    tables=defaultdict(list)
    for region in REGIONS:
        rows=records(root,region)
        for clean in ([False,True] if region=="974" else [False]):
            inv, keys, bydate=cohort(rows,region,block,clean)
            tables["inventory"].append(inv)
            fixed(tables,region,block,inv["check"],keys,bydate)
            rolling(tables,region,block,inv["check"],bydate)
    for name, rows in tables.items():
        emit(output/(name+".csv"), rows)
    print("Block",block, {k:len(v) for k,v in tables.items()})
    for r in tables["scores"]:
        if (r["network"],r["check"],r["model"],r["timing"],r["stratum"])==("full","original","inverse4","current","all"):
            print(r["department"],r["sites"],r["n"],"MAE / order / loss", *(f"{float(r['delta_'+k]):+.6f}" for k in ("mae","order","loss")))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]))
