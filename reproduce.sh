#!/bin/sh
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0
sha256sum -c --quiet SHA256SUMS
python3 -IB checks/verify.py
(cd network && python3 -IB run.py)
(cd repeat && python3 -IB run.py)
(cd bounds && python3 -IB example.py)
sha256sum -c --quiet SHA256SUMS
