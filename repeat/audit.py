"""Independent verification from public monthly observations.

No imports of the analysis modules. Use CSV with header lookup and integer tenths,
a full matrix of independently excluded distances, great-circle bearings, a
pairwise sign identity for loss, and sparse counts of interchangeable omissions.
"""
import csv
from datetime import date, timedelta
from decimal import Decimal
import gzip
from itertools import permutations
import json
import math
from pathlib import Path
import re
import statistics
import sys
from collections import defaultdict, Counter
import numpy as np

IDS = ("department","start","check","network","timing","model","stratum","year","metric")
BLOCKS = (2010,2015,2020)
REGIONS = ("29","67","74","83","974")


class Review:
    def __init__(self,ref,dated):
        self.unseen={}
        self.matches=Counter()
        self.errors=defaultdict(float)
        self.dated=dated
        for p in sorted(ref.glob("*/*.csv")):
            file=p.relative_to(ref).with_suffix("").as_posix()
            if not dated and file.startswith(("dated/","extensions/")) and file!="extensions/calendar":
                continue
            with p.open(encoding="utf-8",newline="") as f:
                for row in csv.DictReader(f):
                    key=self.key(file,row)
                    assert key not in self.unseen
                    self.unseen[key]=row

    @staticmethod
    def key(path,row):
        return (path,*(str(row.get(k,"")) for k in IDS))

    def compare(self,path,row):
        key=self.key(path,row)
        ref=self.unseen.pop(key)
        assert set(ref)==set(row),(key,set(ref)^set(row))
        for k,x in row.items():
            v=ref[k]
            if isinstance(x,(float,np.floating)):
                error=abs(float(v)-x)
                assert error<2e-8,(key,k,x,v,error)
                self.errors[path.split("/")[-1]]=max(self.errors[path.split("/")[-1]],float(error))
            else:
                assert str(x)==v,(key,k,x,v)
        self.matches[path.split("/")[-1]]+=1

    def finish(self):
        assert not self.unseen,(len(self.unseen),list(self.unseen)[:3])
        print("Verified rows",sum(self.matches.values()),dict(sorted(self.matches.items())))
        print("Maximum absolute differences",dict(sorted(self.errors.items())))


def read_source(file):
    with gzip.open(file,"rt",encoding="latin-1",newline="") as f:
        reader=csv.reader(f,delimiter=";")
        fields=next(reader)
        idx=[fields.index(x) for x in "NUM_POSTE AAAAMM LAT LON ALTI RR NBRR QRR RR_ME".split()]
        byblock=defaultdict(list)
        for row in reader:
            time=int(row[idx[1]])
            if time<201001 or time>202412:
                continue
            c,m,x,y,h,v,n,q,est=[row[k] for k in idx]
            byblock[(time//500)*5].append((c,int(m),(float(x),float(y),float(h)),v,n,q,est))
    return byblock


def dates(start):
    return [year*100+m for year in range(start,start+5) for m in range(1,13)]


def monthsize(t):
    y,m=divmod(t,100)
    return (date(y+(m==12),1+m%12,1)-timedelta(1)).day


def panel(check,rows,d,b,clean):
    keys=Counter((i,t) for i,t,*_ in rows)
    geo=defaultdict(set)
    valid=defaultdict(dict)
    values=defaultdict(dict)
    counts=Counter()
    for i,t,point,r,days,q,est in rows:
        geo[i].add(point)
        if est:
            counts["with_est"]+=1
            counts["both_values"]+=int(bool(r))
        if keys[i,t]!=1:
            counts["duplicate_rows"]+=1
        elif not r or Decimal(r)<0:
            counts["absent_or_negative"]+=1
        elif q in ("2","9"):
            counts["q"+q]+=1
        elif not days or monthsize(t)!=int(days):
            counts["partial"]+=1
        else:
            assert q in ("1","0")
            if est:
                counts["eligible_with_est"]+=1
                if clean:
                    continue
            counts["eligible_q"+q]+=1
            value=Decimal(r)*10
            assert value==int(value)
            counts["eligible_zero"]+=int(not value)
            valid[t][i]=point
            values[i][t]=int(value)
    full=sorted(i for i,v in values.items() if len(v)==60)
    stable=[i for i in full if len(geo[i])==1]
    unique={}
    for i in stable:
        xy=next(iter(geo[i]))[:2]
        unique.setdefault(xy,i)
    ids=sorted(unique.values())
    roster={i:next(iter(geo[i])) for i in ids}
    duplicates=sum(len(rec)-len({p[:2] for p in rec.values()}) for rec in valid.values())
    same=len(ids)-len({tuple(values[i][m] for m in dates(b)) for i in ids})
    check.compare(f"{b}/inventory",dict(department=d,start=b,check="no_est" if clean else "original",
        rows=len(rows),ids=len(geo),absent_keys=60*len(geo)-len(keys),changed_location=sum(len(s)>1 for s in geo.values()),
        complete=len(full),stable=len(stable),roster=len(ids),monthly_colocations=duplicates,equal_vectors=same,
        **{k:counts[k] for k in ("duplicate_rows","with_est","both_values","eligible_with_est","absent_or_negative",
                                  "q9","q2","partial","eligible_q0","eligible_q1","eligible_zero")}))
    return roster,valid,values


def distances(p,q):
    """Bearing formulation, robust near coincident locations."""
    a,b=np.deg2rad(np.asarray(p)[:,:2]).T
    x,y=np.deg2rad(np.asarray(q)[:,:2]).T
    a=a[:,None]
    lon=y-b[:,None]
    north=np.cos(a)*np.sin(x)-np.sin(a)*np.cos(x)*np.cos(lon)
    east=np.cos(x)*np.sin(lon)
    dot=np.sin(a)*np.sin(x)+np.cos(a)*np.cos(x)*np.cos(lon)
    return 6371*np.arctan2(np.hypot(east,north),dot)


class Map:
    def __init__(self,sites):
        self.names=sorted(sites)
        self.n=len(sites)
        coords=[sites[k] for k in self.names]
        self.d=distances(coords,coords)
        np.fill_diagonal(self.d,np.inf)
        assert self.d.min()>0
        self.z=np.array([p[2] for p in coords])
        self.row,self.col=np.triu_indices(self.n,k=1)

    def rules(self,k,inverse):
        """Re-sort the full donor list after deleting each station. No rank shortcut."""
        n=self.n
        dist=np.tile(self.d[:,None,:],(1,n+1,1))
        j=np.arange(n)
        dist[:,j,j]=np.inf
        choices=np.argsort(dist,axis=-1,kind="stable")[:,:,:k]
        assert (choices!=np.arange(n)[:,None,None]).all()
        assert (choices[:,:n]!=j[None,:,None]).all()
        picked=np.take_along_axis(dist,choices,axis=2)
        weights=1/(picked*picked) if inverse else np.ones_like(picked)
        weights/=weights.sum(axis=2,keepdims=True)
        links=np.zeros((n,n),dtype=int)
        links[j[:,None],choices[:,-1]]=1
        def apply(v):
            # k contiguous vector operations avoid n by n by k by date allocations.
            out=np.zeros((n,n+1,v.shape[1]))
            for t in range(k):
                out+=v[choices[:,:,t]]*weights[:,:,t,None]
            return out
        return apply,links

    def cuts(self,g,valid=None):
        i,j=self.row,self.col
        exposure=g[i,j]+g[j,i]
        full=np.ones(len(i),dtype=bool) if valid is None else valid[i]&valid[j]
        return {"all":full,"mutual":full&(exposure==2),"neither":full&(exposure==0),
                "one":full&(exposure==1),"near10":full&(self.d[i,j]<=10),
                "high250":full&(np.abs(self.z[i]-self.z[j])>=250)}


def sign(x):
    return np.sign(x)*(np.abs(x)>1e-9)


def score(t,u,a,b,c,e,w=None):
    diff=t-u
    if w is None:
        w=np.ones((diff.shape[0],1))
    def total(x):
        return np.sum(x*w)
    strict=np.sign(diff)
    result=[int(np.sum(w))*diff.shape[1],total(np.abs(strict))]
    for p,q in ((a,b),(c,e)):
        pred=sign(p-q)
        correct=pred*strict
        loss=0.5*total(np.abs(diff)-pred*diff)
        err=(total(np.abs(t-p))+total(np.abs(u-q)))/2
        result.extend((total(pred==0),total((pred==0)&(strict!=0)),total(correct==1),float(err),float(loss)))
    return np.asarray(result,dtype=float)


def summarize(s):
    row={"n":int(s[0]),"strict":int(s[1])}
    for name,v in (("first",s[2:7]),("joint",s[7:])):
        row[name+"_ties"]=int(v[0])
        row[name+"_strict_ties"]=int(v[1])
        row[name+"_wins"]=int(v[2])
        row[name+"_mae"]=v[3]/s[0] if s[0] else ""
        row[name+"_order"]=(2*v[2]+v[1])/(2*s[1]) if s[1] else ""
        row[name+"_loss"]=v[4]/s[0] if s[0] else ""
    for m in ("mae","order","loss"):
        row["delta_"+m]=row["first_"+m]-row["joint_"+m] if row["first_"+m]!="" else ""
    return row


def matched(i,j,truth,fitted):
    return score(truth[i],truth[j],fitted[i,-1],fitted[j,-1],fitted[i,j],fitted[j,i])


def third(i,j,y,pred,links):
    """Group z outside the two k-neighbour lists, then count exceptions directly."""
    idx=np.arange(len(i))
    involved=(links[i]|links[j]).astype(bool)
    involved[idx,i]=False
    involved[idx,j]=False
    times=len(links)-2-involved.sum(axis=1)
    out=score(y[i],y[j],pred[i,-1],pred[j,-1],pred[i,j],pred[j,i],times[:,None])
    each,z=np.nonzero(involved)
    for start in range(0,len(each),2500):
        pick=slice(start,start+2500)
        r,c,other=i[each[pick]],j[each[pick]],z[pick]
        out+=score(y[r],y[c],pred[r,other],pred[c,other],pred[r,c],pred[c,r])
    return out


def recon_calendar(check,params,i,j,y,pred):
    target=y[i]-y[j]
    solo=sign(pred[i,-1]-pred[j,-1])
    joint=sign(pred[i,j]-pred[j,i])
    denoms=(int((target!=0).sum()),target.size)
    cube=np.zeros((4,4,2))
    for a in range(4):
        u=target[:,a*12:(a+1)*12]
        for b in range(4):
            idx=slice(b*12,(b+1)*12)
            vv=joint[:,idx]-solo[:,idx]
            cube[a,b,0]=np.sum(vv*np.sign(u))/(2*denoms[0])
            cube[a,b,1]=np.sum(vv*u)/(2*denoms[1])
    vals=[]
    deranged=[]
    for perm in permutations(range(4)):
        score0=sum(cube[k,l] for k,l in enumerate(perm))
        vals.append(score0)
        if not any(k==l for k,l in enumerate(perm)):
            deranged.append(score0)
    for z,how in enumerate(("order","loss")):
        all24=[v[z] for v in vals]
        nines=[v[z] for v in deranged]
        expected=statistics.mean(all24)
        check.compare("extensions/calendar",dict(**params,metric=how,denominator=denoms[z],aligned=all24[0],
            all_mean=expected,covariance=all24[0]-expected,different_mean=statistics.mean(nines),
            min_24=min(all24),max_24=max(all24),min_9=min(nines),max_9=max(nines)))


def time_control(check,d,b,tag,valid,values):
    running=defaultdict(list)
    months=[]
    for current in dates(b)[12:]:
        old=current-100
        unique={}
        for i in sorted(valid[old],reverse=True):
            unique[valid[old][i][:2]]=i
        codes=set(unique.values())
        tested={i for i in codes if valid[old][i]==valid[current].get(i)}
        if len(codes)<10 or len(tested)<2:
            continue
        months.append((len(codes),len(tested)))
        graph=Map({k:valid[old][k] for k in codes})
        rule,g=graph.rules(4,True)
        x=np.array([values[i][old] for i in graph.names],float)[:,None]/10
        y=np.array([values[i][current] if i in tested else -1 for i in graph.names],float)[:,None]/10
        pred=rule(x)
        cuts=graph.cuts(g,y.ravel()>=0)
        for group in ("all","mutual"):
            chosen=cuts[group]
            running[group].append(matched(graph.row[chosen],graph.col[chosen],y,pred))
    for g,v in running.items():
        size,n=zip(*months)
        check.compare(f"{b}/rolling",dict(department=d,start=b,check=tag,stratum=g,
            months=len(n),minimum_past=min(size),maximum_past=max(size),
            past_readings=sum(size),opportunities=sum(n),**summarize(np.sum(v,axis=0))))


def keep_groups(site):
    east=sorted(site,key=lambda i:(site[i][1],i))
    zone=defaultdict(int)
    for k in range(2):
        row=east[len(east)*k//2:len(east)*(k+1)//2]
        for j,i in enumerate(sorted(row,key=lambda i:(site[i][0],i))):
            zone[i]=1+2*k+int(j>=len(row)//2)
    return [{"id":f"omit_{r}","site":{i:s for i,s in site.items() if zone[i]!=r}} for r in range(1,5)]


def score_panel(check,d,b,site,values,tag):
    if len(site)<10:
        return
    prefix={"history":"extensions","catalog":"extensions","dated":"dated"}.get(tag,str(b))
    masks=[{"id":"full","site":site}]
    if tag=="original":
        masks+=keep_groups(site)
    for entry in masks:
        network=entry["id"]
        if len(entry["site"])<6:
            continue
        graph=Map(entry["site"])
        base=dict(department=d,start=b,check=tag,network=network,sites=graph.n)
        use_all=network=="full" and tag=="original"
        recipes=[("inverse4",4,True)]
        if use_all:
            recipes.extend((("nearest",1,False),("mean4",4,False),("inverse8",8,True)))
        xv=np.array([[values[i][t] for t in dates(b)] for i in graph.names],float)/10
        y=xv[:,12:]
        for name,k,inverse in recipes:
            fn,g=graph.rules(k,inverse)
            cuts=graph.cuts(g)
            if name=="inverse4":
                check.compare(prefix+"/network",dict(**base,mutual=int(cuts["mutual"].sum()),
                    one=int(cuts["one"].sum()),neither=int(cuts["neither"].sum()),min_km=graph.d.min(),
                    median_fourth_km=statistics.median(np.sort(graph.d,axis=1)[:,3]),
                    alt_span_m=float(max(graph.z)-min(graph.z))))
            result=fn(xv)
            for timing,pred in (("previous",result[:,:,:48]),("current",result[:,:,12:])):
                labels=dict(**base,timing=timing)
                for group,mask in cuts.items():
                    if group in ("near10","high250") and (not use_all or name!="inverse4"):
                        continue
                    i,j=graph.row[mask],graph.col[mask]
                    stats=matched(i,j,y,pred)
                    info=dict(**labels,stratum=group)
                    check.compare(prefix+"/scores",dict(**info,model=name,**summarize(stats)))
                    if not (use_all and name=="inverse4" and group in ("all","mutual")):
                        continue
                    for ix in range(4):
                        sl=slice(ix*12,(ix+1)*12)
                        sub=matched(i,j,y[:,sl],pred[:,:,sl])
                        check.compare(prefix+"/years",dict(**info,year=b+ix+1,**summarize(sub)))
                    third_stats=third(i,j,y,pred,g)
                    check.compare(prefix+"/exchange",dict(**info,multiplicity=graph.n-2,
                                                           **summarize(third_stats)))
                    if timing=="current":
                        recon_calendar(check,dict(department=d,start=b,stratum=group),i,j,y,pred)


def stream_profiles(root,d):
    target=root/(d+".part")
    def read_all():
        decoder=json.JSONDecoder()
        frag=""
        with (target if target.exists() else root/"fiches.json").open(encoding="utf8") as s:
            for text in iter(lambda:s.read(512*1024),""):
                frag+=text
                pos=0
                while pos<len(frag):
                    match=re.compile(r"[\s,\[\]]*").match(frag,pos)
                    pos=match.end()
                    if pos>=len(frag):
                        break
                    try:
                        obj,pos=decoder.raw_decode(frag,pos)
                    except ValueError:
                        break
                    if obj["id"].startswith(d):
                        yield obj
                frag=frag[pos:]
                assert len(frag)<16000000
        assert not frag.strip(",] \n\t")
    coll=defaultdict(list)
    for item in read_all():
        rows=[]
        for r in item["positions"]:
            begin=date.fromisoformat(r["dateDebut"][:10]) if r.get("dateDebut") else None
            end=date.fromisoformat(r["dateFin"][:10]) if r.get("dateFin") else date.max
            rows.append((begin,end,(r["latitude"],r["longitude"],r["altitude"])))
        coll[item["id"]].append(rows)
    return coll


def reposition(check,d,b,site,values,profiles):
    dated={}
    hist={}
    reasons=Counter()
    lo,hi=date(b,1,1),date(b+4,12,31)
    for code,(x,y,z) in site.items():
        if len(profiles[code])!=1:
            reasons["unresolved"]+=1
            continue
        places=[r for r in profiles[code][0] if (r[0] or date.min)<=hi and r[1]>=lo]
        if len(places)>1:
            reasons["multiple"]+=1
        elif len(places)==0 or not places[0][0] or places[0][0]>lo or places[0][1]<hi:
            reasons["gap"]+=1
        else:
            p=tuple(float(a) for a in places[0][2])
            hist[code]=p
            if max(abs(p[0]-x),abs(p[1]-y))>0.0000011:
                reasons["coordinate"]+=1
            elif abs(p[2]-z)>0.5:
                reasons["altitude"]+=1
            else:
                dated[code]=(x,y,z)
    check.compare("dated/coverage",dict(department=d,start=b,roster=len(site),accepted=len(dated),
            **{k:reasons[k] for k in ("unresolved","multiple","gap","coordinate","altitude")}))
    score_panel(check,d,b,dated,values,"dated")
    geo={}
    for k in sorted(hist,reverse=True):
        geo[hist[k][:2]]=k
    old={k:site[k] for k in sorted(geo.values())}
    new={k:hist[k] for k in old}
    graph1=Map(old)
    graph2=Map(new)
    g=graph1.rules(4,True)[1]
    v=graph2.rules(4,True)[1]
    displacement=np.diag(distances(list(old.values()),list(new.values())))*1000
    count=[int((displacement<=n).sum()) for n in (1,10,100,1000)]
    check.compare("extensions/changes",dict(department=d,start=b,sites=len(new),edges=4*len(new),
        retained=int((g*v).sum()),changed=int((g*(1-v)).sum()),to_1m=count[0],to_10m=count[1]-count[0],
        to_100m=count[2]-count[1],to_1km=count[3]-count[2],over_1km=len(old)-count[3]))
    score_panel(check,d,b,old,values,"catalog")
    score_panel(check,d,b,new,values,"history")


def run(root,ref,dated=True):
    check=Review(ref,dated)
    for d in REGIONS:
        source=read_source(root/(d+".csv.gz"))
        if dated:
            profiles=stream_profiles(root,d)
        for b in BLOCKS:
            site,valid,values=panel(check,source[b],d,b,False)
            score_panel(check,d,b,site,values,"original")
            time_control(check,d,b,"original",valid,values)
            if dated:
                reposition(check,d,b,site,values,profiles)
            if d=="974":
                s,v,y=panel(check,source[b],d,b,True)
                score_panel(check,d,b,s,y,"no_est")
                time_control(check,d,b,"no_est",v,y)
        print("Reconstructed department",d,flush=True)
    check.finish()


if __name__=="__main__":
    run(Path(sys.argv[1]),Path(sys.argv[2]),"--monthly-only" not in sys.argv)

