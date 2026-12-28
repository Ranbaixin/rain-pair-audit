"""Optional, anonymous retrieval of missing public inputs. No requests at import."""
import hashlib
import json
from pathlib import Path
import re
import tempfile
import time
from urllib.error import HTTPError
from urllib.request import Request, build_opener, HTTPRedirectHandler, ProxyHandler

from source import HERE, read, project, projected_hash, cohort, BLOCKS

HOST="https://meteofrance.s3.sbg.io.cloud.ovh.net/data/synchro_ftp/BASE/"
CATALOG="https://www.data.gouv.fr/api/1/datasets/6569b3d7d193b4daf2b43edc/"


class Direct(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        raise ValueError("Use a verified source copy if the data host changes")


def request(url, maximum, begin=None):
    assert url==CATALOG or url.startswith(HOST)
    head={"User-Agent":"station-pair-replay/1","Accept-Encoding":"identity"}
    if begin is not None:
        head["Range"]=f"bytes={begin}-{begin+maximum-1}"
    time.sleep(2)
    req=Request(url,headers=head)
    with build_opener(ProxyHandler({}),Direct()).open(req,timeout=90) as resp:
        if begin is not None and (resp.status!=206 or
            not resp.headers.get("Content-Range","").lower().startswith(f"bytes {begin}-")):
            raise ValueError("A bounded byte range is required")
        buf=resp.read(maximum+1)
        assert 0<len(buf)<=maximum
        return buf


def put(path,data):
    with path.open("xb") as out:
        out.write(data)
    print(path.name,len(data),"bytes")


def recover_fragment(blob,d):
    """Trim extra bytes around the fixed archive offset after small catalog edits."""
    tags=list(re.finditer(rb'"id"\s*:\s*"(\d{8})"\s*}',blob))
    hits=[i for i,t in enumerate(tags) if t[1].decode().startswith(d)]
    if not hits or min(hits)==0 or max(hits)==len(tags)-1:
        raise ValueError("Profile offsets have changed. Use local fiches.json or --monthly-only.")
    return blob[tags[min(hits)-1].end():tags[max(hits)].end()].strip(b", \r\n\t")


def fetch(root,dated=True,get=request):
    root.mkdir(exist_ok=True,parents=True)
    cached_catalog=None
    for meta in read(HERE/"inputs.csv"):
        out=root/meta["file"]
        if out.exists():
            continue
        try:
            raw=get(meta["url"],6000000)
        except HTTPError as exc:
            if exc.code!=404:
                raise
            if cached_catalog is None:
                cached_catalog=json.loads(get(CATALOG,5000000))
            d=meta["department"]
            title=f"MENS_departement_{d}_periode_1950-"
            current,=[r["url"] for r in cached_catalog["resources"] if r["title"].startswith(title)]
            raw=get(current,6000000)
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            probe=Path(tmp)/"input.gz"
            probe.write_bytes(raw)
            if projected_hash(project(probe))!=meta["projection_sha256"]:
                raise ValueError(out.name+" changed. Need the recorded reference copy.")
        put(out,raw)
    if not dated or (root/"fiches.json").is_file():
        return
    from positions import projection,parse
    for meta in read(HERE/"history.csv"):
        out=root/meta["file"]
        if out.exists():
            continue
        start,length=int(meta["first_byte"]),int(meta["bytes"])
        data=get(meta["url"],length,start)
        if hashlib.sha256(data).hexdigest()!=meta["sha256"]:
            pad=800000
            data=recover_fragment(get(meta["url"],length+2*pad,start-pad),meta["department"])
        d=meta["department"]
        rows=project(root/(d+".csv.gz"))
        sites=set().union(*(set(cohort(rows,d,b)[1]) for b in BLOCKS))
        if projection(parse(data),sites)[1]!=meta["projection_sha256"]:
            raise ValueError(out.name+" has changed. Use a matching archive or --monthly-only.")
        put(out,data)

