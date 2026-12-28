# Copyright 2026 Ran Baixin. Developed with OpenAI Codex (GPT-6).
# SPDX-License-Identifier: Apache-2.0
"""Separate full enumeration with a C++17 compiler and a fresh build directory."""
import argparse
import math
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from network import ROOT, load, read


def direct_inputs(data, coords, first, last):
    # Derive donor distances independently using cross products of unit vectors.
    panel = {(y, s, m): v for y, s, m, v in data if first <= y <= last}
    names = sorted({s for y, s, m in panel})
    n, length = len(names), 12*(last-first+1)
    assert len(panel) == n*length
    y = [[panel[year, s, month] for year in range(first, last+1) for month in range(1, 13)]
         for s in names]
    points = []
    for s in names:
        a, b = coords[s]
        points.append((math.cos(a)*math.cos(b), math.cos(a)*math.sin(b), math.sin(a)))
    yield f"{n} {length}"
    for i, (x, z, w) in enumerate(points):
        candidates = []
        for j, (p, q, r) in enumerate(points):
            if j == i:
                continue
            d = math.atan2(math.hypot(z*r-w*q, w*p-x*r, x*q-z*p), x*p+z*q+w*r)
            candidates.append((d, j))
        yield " ".join(map(str, y[i]))
        for u in range(n):
            if i == u:
                continue
            near = sorted((d, j) for d, j in candidates if j != u)[:4]
            total = sum(d**-2 for d, _ in near)
            values = [sum(y[j][t]/d**2 for d, j in near)/total for t in range(length)]
            yield " ".join(map(str, values))


def run(folder, companion, build):
    if not __debug__:
        raise SystemExit("Do not disable assertions.")
    build = build.resolve()
    build.mkdir(mode=0o700)
    exe = build / "direct"
    subprocess.run(["g++", "-std=c++17", "-O2", "-Wall", "-Wextra", "-Werror",
                    str(ROOT / "direct.cpp"), "-o", str(exe)], check=True)
    data, coords = load(folder, companion)
    reference = read(ROOT / "tables" / "complete.csv")
    fields = ("common_min_raw", "uniform_raw", "common_max_raw", "five_min_raw", "five_max_raw",
              "blocks_vary", "needs_ten_min", "needs_ten_max")
    for phase, a, b in (("later", 2012, 2015), ("roster", 2016, 2016)):
        numbers = "\n".join(direct_inputs(data, coords, a, b))+"\n"
        output = subprocess.check_output([exe], text=True, input=numbers).splitlines()
        count = int(output[0])
        for metric, line in zip(("order", "shortfall"), output[1:], strict=True):
            row = next(r for r in reference if r["phase"] == phase and r["metric"] == metric)
            assert count == int(row["blocks"])
            assert list(map(int, line.split())) == [int(row[k]) for k in fields]
            print(phase, metric, "blocks", count, "partitions", 15*count, "integer totals agree")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("public_inputs", type=Path)
    parser.add_argument("companion_folder", type=Path)
    parser.add_argument("fresh_build_directory", type=Path)
    arg = parser.parse_args()
    run(arg.public_inputs, arg.companion_folder, arg.fresh_build_directory)
