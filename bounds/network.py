# Copyright 2026 Ran Baixin. Developed with OpenAI Codex (GPT-6).
# SPDX-License-Identifier: Apache-2.0
"""Parse three frozen public inputs locally. No API credentials or network access."""

import csv
import hashlib
import math
import re
import subprocess
from pathlib import Path

FILES = {
    "rainfall.arff": "8acdc159b12a381f0c90a10bb0db47a5585c56992c725c80f610ceb3cbc88e4a",
    "splits-168889.arff": "111f11fc244704b29b0935f5973e10add7f0c3de5c47b8e8087df1c73508533e",
    "stations.pdf": "664315d3c565a508e8bfba05969e19f3f48a45638cf996b031e8a3841ae9d752",
    "crosswalk.csv": "f53ab2cab633cd4cfdee1ad7ae00cd3c197929ed188bfb2735b29023828e0b6a",
}
PHASES = {"pilot": range(2009, 2012), "later": range(2012, 2016), "roster": (2016,)}
ROOT = Path(__file__).resolve().parent


def read(path):
    with path.open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def exact(path):
    assert hashlib.sha256(path.read_bytes()).hexdigest() == FILES[path.name]
    return path


def arff(path):
    with exact(path).open(encoding="utf8", newline="") as f:
        for line in f:
            if line.strip().lower() == "@data":
                break
        yield from csv.reader(f)


def load(folder, companion):
    months = "January February March April May June July August September October November December".split()
    data = [(int(y), s, months.index(m)+1, int(v))
            for y, s, m, v in arff(folder / "rainfall.arff")]
    assert len(data) == 16755
    page = subprocess.check_output(["pdftotext", "-f", "8", "-l", "8", "-layout",
                                    str(exact(folder / "stations.pdf").resolve()), "-"])
    entries = {}
    for row in page.splitlines():
        if re.match(rb"\s*\d{5}\s+\d{5}\s", row):
            fields = re.findall(rb"\b\d\d\.\d\d\b", row)
            assert len(fields) >= 2
            entries[row.split()[1].decode()] = tuple(math.radians(float(x)) for x in fields[:2])
    coords = {r["station"]: entries[r["wmo"]] for r in read(exact(companion / "crosswalk.csv"))}
    assert len(entries) == 35 and len(set(coords.values())) == len(coords) == 33
    assert set(coords) == {s for _, s, _, _ in data}
    return data, coords


def panel(data, coords, phase):
    years = PHASES[phase]
    names = sorted({s for y, s, m, v in data if y in years})
    n = len(names)
    assert n == (32 if phase == "roster" else 33)
    lookup = {(y, s, m): r for r, (y, s, m, v) in enumerate(data) if y >= 2008}
    assert len(lookup) == sum(y >= 2008 for y, s, m, v in data)
    ids = [[lookup[y, s, m] for y in years for m in range(1, 13)] for s in names]
    curr = [[data[r][3] for r in rows] for rows in ids]
    lag = [[data[lookup[y-1, s, m]][3] for y in years for m in range(1, 13)] for s in names]
    dist = []
    for s in names:
        a, b = coords[s]
        row = []
        for t in names:
            u, v = coords[t]
            h = math.sin((a-u)/2)**2+math.cos(a)*math.cos(u)*math.sin((b-v)/2)**2
            row.append(2*math.asin(math.sqrt(h)))
        assert len(set(row)) == n
        dist.append(row)
    return ids, curr, lag, dist


def estimator(dist, i, omitted):
    use = [j for j in range(len(dist)) if i != j and j not in omitted]
    top = sorted(use, key=dist[i].__getitem__)[:4]
    assert len(top) == 4
    w = [1/dist[i][j]**2 for j in top]
    return tuple((j, a/math.fsum(w)) for j, a in zip(top, w, strict=True))


def forecasts(dist, values, rule):
    count = len(values)
    columns = tuple(zip(*values, strict=True))
    p = {}
    for i in range(count):
        for j in range(count):
            if i == j:
                continue
            if rule == "mean":
                p[i, j] = tuple((sum(v)-v[i]-v[j])/(count-2) for v in columns)
            else:
                assert rule == "idw4"
                w = estimator(dist, i, {j})
                p[i, j] = tuple(math.fsum(a*v[k] for k, a in w) for v in columns)
    return p


def publish(name, records, out):
    import io

    f = io.StringIO()
    w = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(records)
    raw = f.getvalue().encode()
    if out is not None:
        with (out / name).open("xb") as g:
            g.write(raw)
    else:
        assert raw == (ROOT / "tables" / name).read_bytes(), name
    print(name, len(records), hashlib.sha256(raw).hexdigest())
