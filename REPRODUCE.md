# Verify the paired-station report

Run `sh reproduce.sh` at the repository root with CPython 3.12 or later and GNU coreutils. It verifies the manifest, checks the report against the tables, replays the two component checks and runs a finite example. This path needs only the Python standard library. Numerical assertions must stay enabled. It checks the supplied summaries without reconstructing the weather observations.

## From public sources

Use 64-bit Linux, CPython 3.12, Poppler's `pdftotext` and GNU C++17. Make separate private directories for the two input collections. The numerical commands are deterministic. They preserve any files they download.

    set -eu
    root=$PWD
    work=$(mktemp -d)
    python3.12 -m venv "$work/env"
    py="$work/env/bin/python"
    "$py" -m pip install -r network/requirements.txt -r repeat/requirements.txt
    export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
    (cd network && "$py" -IB run.py --fetch "$work/bd")
    (cd repeat && "$py" -IB run.py --fetch "$work/fr")

The [primary](network/README.md) and [replication](repeat/README.md) guides explain the input hashes, acceptable source updates and the cached `--inputs` option. The station history is a changing resource. Keep downloaded inputs outside the checkout. A changed source can prevent a strict reconstruction.

## Finite calculations

In the same shell, run the following. The 30,206,400-partition cross-check uses an independently compiled C++ program.

    cd "$root/bounds"
    "$py" -IB center.py "$work/bd" "$root/network"
    "$py" -IB bounds.py "$work/bd" "$root/network"
    "$py" -IB all_blocks.py "$work/bd" "$root/network"
    "$py" -IB independent.py "$work/bd" "$root/network" "$work/cpp"
    cd "$root"

With Lean 4.36.0 and `leanchecker` on the path, run `(cd bounds && "$py" -IB proof_check.py "$work/lean")`. The [formal scope](bounds/README.md) separates the checked finite identities from the empirical calculations and written arguments.

## Public benchmark

Use `"$py" -IB official/public_runs.py` at the root. It reads anonymous records and prediction files at OpenML, checks the frozen [setups](official/parameters.json) and [receipts](official/runs.json), and recomputes the scores. The input reconstruction under `network` also checks the original fold experiment. All altered exclusions and paired allocations are local analyses. No submission credential or upload is involved.

## Rebuild the report

The text, graphics and tables are typeset locally with Typst's bundled fonts. In a fresh checkout at the cited release revision, the following commands build the PDF in a private working directory. The first two commands install the pinned Python binding. They are unnecessary for numerical verification.

    python3 -m venv .venv
    .venv/bin/python -m pip install -r requirements-report.txt
    .venv/bin/python -IB report/render.py --date 2026-12-28 \
      --doi 10.5281/zenodo.25714405 --repository https://github.com/Ranbaixin/rain-pair-audit \
      --revision "$(git rev-parse HEAD)" --out .local/report.pdf

Use `--draft` in place of the DOI, repository and revision arguments if the checkout has been modified. The script refuses to replace an existing PDF with different bytes. Use a fresh output path when experimenting. There is no CI upload or background process.
