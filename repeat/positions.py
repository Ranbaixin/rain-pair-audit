"""Optional dated position checks for the complete MENSQ cohorts."""
from collections import Counter, defaultdict
import datetime as dt
import hashlib
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from source import BLOCKS, REGIONS, HERE, records, cohort, emit, read, digest
from measure import fixed

HISTORY = "https://meteofrance.s3.sbg.io.cloud.ovh.net/data/synchro_ftp/BASE/METADONNEES_STATION/fiches.json"
FIRST_BYTE = dict(zip(REGIONS,(56819521,130504668,151350210,167595853,188385668),strict=True))


def parse(blob):
    """The public service calls this GeoJSON. The actual response is a JSON array."""
    data = json.loads(b"[" + blob + b"]")
    assert all(isinstance(obj,dict) and "id" in obj and "positions" in obj for obj in data)
    return data


def covering(root,d,ids):
    """Read a saved fragment, or extract complete records from a local national file."""
    piece=root/(d+".part")
    if piece.is_file():
        return parse(piece.read_bytes())
    full=root/"fiches.json"
    if not full.is_file():
        raise FileNotFoundError(f"Need {piece.name} or a matching fiches.json in {root}")
    import re
    # Source structure has top-level profiles terminating with an eight-digit id.
    pat=re.compile(rb'"id"\s*:\s*"(\d{8})"\s*}')
    buf=b""
    objects=[]
    with full.open("rb") as stream:
        assert stream.read(1)==b"["
        for incoming in iter(lambda:stream.read(2**18), b""):
            buf+=incoming
            last=0
            for match in pat.finditer(buf):
                if match[1].decode() in ids:
                    objects.append(json.loads(buf[last:match.end()].strip(b", \r\n\t")))
                last=match.end()
            buf=buf[last:]
            if len(buf) > 16000000:
                raise ValueError("unexpected national station format")
    return objects


def projection(objects, ids):
    """Canonical history of needed keys. Ignore changes after the 2024 archive ends."""
    projected=defaultdict(list)
    for r in objects:
        key=r["id"]
        if key not in ids:
            continue
        places=[]
        for p in r["positions"]:
            start=(p.get("dateDebut") or "")[:10]
            end=(p.get("dateFin") or "9999-12-31")[:10]
            if start:
                dt.date.fromisoformat(start)
            dt.date.fromisoformat(end)
            if start>"2024-12-31" or end<"2010-01-01":
                continue
            s=max(start,"2010-01-01") if start else ""
            e=min(end,"2024-12-31")
            places.append((s,e,*(float(p[k]) for k in ("latitude","longitude","altitude"))))
        projected[key].append(sorted(places))
    assert set(projected)==ids
    raw=json.dumps(projected,sort_keys=True,separators=(",",":")).encode()
    return projected,hashlib.sha256(raw).hexdigest()


def eligible(profile, start, location):
    if len(profile)!=1:
        return "unresolved"
    s,e=f"{start}-01-01",f"{start+4}-12-31"
    live=[p for p in profile[0] if p[0]<=e and p[1]>=s]
    if len(live)>1:
        return "multiple"
    if not live or not live[0][0] or live[0][0]>s or live[0][1]<e:
        return "gap"
    loc=live[0][2:]
    if abs(location[0]-loc[0])>1.1e-6 or abs(location[1]-loc[1])>1.1e-6:
        return "coordinate"
    if abs(location[2]-loc[2])>0.5:
        return "altitude"
    return "accepted"


def main(root,output,create=False):
    tables=defaultdict(list)
    manifests=[]
    for d in REGIONS:
        rows=records(root,d)
        panels={b:cohort(rows,d,b) for b in BLOCKS}
        ids=set().union(*(set(keys) for _,keys,_ in panels.values()))
        obj=covering(root,d,ids)
        pos,src=projection(obj,ids)
        if create:
            path=root/(d+".part")
            manifests.append(dict(department=d, file=path.name, first_byte=FIRST_BYTE[d],
                                  bytes=path.stat().st_size,sha256=digest(path),
                                  projection_sha256=src,url=HISTORY))
        else:
            meta,=[m for m in read(HERE/"history.csv") if m["department"]==d]
            if src!=meta["projection_sha256"]:
                raise ValueError("Dated site histories differ for "+d)
        for b,(_,keys,bydate) in panels.items():
            sites=bydate[b*100+1]
            reasons={i:eligible(pos[i],b,sites[i][:3]) for i in keys}
            count=Counter(reasons.values())
            keep=[i for i in keys if reasons[i]=="accepted"]
            print(d,b, len(keys),"retained",len(keep),dict(count))
            tables["coverage"].append(dict(department=d,start=b,roster=len(keys),
                **{k:count[k] for k in ("unresolved","multiple","gap","coordinate","altitude","accepted")}))
            fixed(tables,d,b,"dated",keep,bydate)
    if create:
        emit(HERE/"history.csv",manifests)
    for name, values in tables.items():
        emit(output/(name+".csv"),values)


if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]),"--create" in sys.argv)
