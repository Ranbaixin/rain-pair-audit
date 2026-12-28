"""Offline consistency check by default. Full replay takes a local input folder."""
import argparse
import math
import os
from pathlib import Path
import sys
import tempfile
import time
if not __debug__:
    raise RuntimeError("Please enable Python assertions")
for key in ("OMP_NUM_THREADS","MKL_NUM_THREADS","OPENBLAS_NUM_THREADS","NUMEXPR_NUM_THREADS",
            "VECLIB_MAXIMUM_THREADS","BLIS_NUM_THREADS"):
    os.environ[key]="1"
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))


def integrity():
    import hashlib
    seen=set()
    for line in (HERE/"SHA256SUMS").read_text(encoding="utf8").splitlines():
        expected,name=line.split("  ")
        p=HERE/name
        assert p.resolve().is_relative_to(HERE) and p.is_file() and not p.is_symlink()
        assert name not in seen and hashlib.sha256(p.read_bytes()).hexdigest()==expected,name
        seen.add(name)
    print("Verified package entries",len(seen),flush=True)


def compare(root,dated):
    from source import read
    count=0
    expected=set()
    for ref in (HERE/"results").glob("*/*.csv"):
        rel=ref.relative_to(HERE/"results")
        if not dated and rel.parts[0] in ("dated","extensions") and rel.name!="calendar.csv":
            continue
        expected.add(rel)
        left,right=read(ref),read(root/rel)
        assert len(left)==len(right)
        for a,b in zip(left,right,strict=True):
            assert list(a)==list(b)
            count+=1
            for k,v in a.items():
                if v==b[k]:
                    continue
                assert v and b[k] and not v.isdecimal(),(rel,k,v,b[k])
                assert math.isclose(float(v),float(b[k]),abs_tol=2e-9,rel_tol=5e-11),(rel,k,v,b[k])
    assert expected=={p.relative_to(root) for p in root.glob("*/*.csv")}
    print("Rebuilt tables",len(expected),"rows",count,flush=True)


def replay(inputs,dated):
    import numpy
    import source,measure,extensions,positions,audit
    started=time.monotonic()
    print("Python",sys.version.split()[0],"NumPy",numpy.__version__,flush=True)
    with tempfile.TemporaryDirectory(prefix="two-stations-") as tmp:
        root=Path(tmp)
        for block in source.BLOCKS:
            measure.main(inputs,root/str(block),block)
        if dated:
            positions.main(inputs,root/"dated")
        extensions.main(inputs,root/"extensions",calendar_only=not dated)
        compare(root,dated)
        audit.run(inputs,root,dated)
    print(f"Independent replay passed in {time.monotonic()-started:.2f} seconds",flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    source_choice=parser.add_mutually_exclusive_group()
    source_choice.add_argument("--inputs",type=Path,help="Read original data from this local directory")
    source_choice.add_argument("--fetch",type=Path,help="Retrieve missing public files and keep them in this directory")
    parser.add_argument("--monthly-only",action="store_true",help="Omit the extra historical-location checks in the source replay")
    args=parser.parse_args()
    integrity()
    import tables
    tables.verify()
    inputs=args.inputs or args.fetch
    if inputs is not None:
        if args.fetch:
            import fetch
            fetch.fetch(inputs,dated=not args.monthly_only)
        replay(inputs.resolve(),dated=not args.monthly_only)
    elif args.monthly_only:
        parser.error("--monthly-only requires --inputs or --fetch")
