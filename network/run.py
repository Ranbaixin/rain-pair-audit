#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Offline verification by default. Reproduce from user-selected public inputs on request."""
import argparse
import hashlib
import math
import os
from pathlib import Path
import sys
import tempfile
import time
for variable in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS',
                 'BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[variable]='1'
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import source


def compare(a,b):
    reference=source.read(a)
    computed=source.read(b)
    assert len(reference)==len(computed) and reference[0].keys()==computed[0].keys(),a
    for n,(left,right) in enumerate(zip(reference,computed)):
        for k,s in left.items():
            v=right[k]
            if s==v:
                continue
            if any(c in s+v for c in '.eE'):
                try:
                    if math.isclose(float(s),float(v),rel_tol=5e-11,abs_tol=2e-9):
                        continue
                except ValueError:
                    pass
            raise ValueError((a.name,n,k,s,v))


def replay(folder,fetch=False):
    start=time.monotonic()
    source.verify(folder,fetch=fetch)
    import geography,official,exchange,audit,site_check
    import sklearn,scipy,numpy
    print('Python',sys.version.split()[0],'NumPy',numpy.__version__,'SciPy',scipy.__version__,'sklearn',sklearn.__version__)
    with tempfile.TemporaryDirectory(prefix='station-coverage-') as temp:
        out=Path(temp)/'results'
        private=Path(temp)/'predictions'
        source.profile(folder,out)
        for phase in ('pilot','later','roster'):
            geography.stage(folder,out,phase)
        official.predict(folder,out,private)
        exchange.run(folder,out)
        site_check.run(folder,out)
        audit.run(folder,out,private)
        paths={p.relative_to(out) for p in out.rglob('*.csv')}
        expected={p.relative_to(ROOT/'results') for p in (ROOT/'results').rglob('*.csv')}
        assert paths==expected
        for key in sorted(paths):
            compare(ROOT/'results'/key,out/key)
    print('Source replay passed for',len(paths),'tables in',round(time.monotonic()-start,2),'seconds')


def offline():
    manifest=(ROOT/'SHA256SUMS').read_text().splitlines()
    names=set()
    for line in manifest:
        h,path=line.split('  ',1)
        assert path not in names and not Path(path).is_absolute() and '..' not in Path(path).parts
        names.add(path)
        assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==h,path
    expected={str(p.relative_to(ROOT)) for p in (ROOT/'results').rglob('*.csv')}
    assert expected<=names and len(expected)==20
    stages=source.read(ROOT/'stages.csv')
    for row in stages:
        assert row['path'] in names and hashlib.sha256((ROOT/row['path']).read_bytes()).hexdigest()==row['sha256']
    print('Verified',len(names),'SHA-256 digests and',len(stages),'local checkpoint entries')
    import tables
    tables.check(ROOT/'results')
    import chart
    assert (ROOT/'comparison.html').read_text(encoding='utf-8')==chart.render(ROOT/'results')
    print('Interactive summary matches aggregate files')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Assertions required. Remove -O or PYTHONOPTIMIZE.')
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group()
    group.add_argument('--inputs',type=Path,help='read previously obtained source files from here')
    group.add_argument('--fetch',type=Path,help='download missing public inputs here before replay')
    args=parser.parse_args()
    offline()
    if args.inputs or args.fetch:
        replay(args.inputs or args.fetch,fetch=bool(args.fetch))
