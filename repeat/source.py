"""Public MENSQ data, full-window eligibility and provenance. No network at import."""
import calendar
import csv
import gzip
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

REGIONS = ("29", "67", "74", "83", "974")
BLOCKS = (2010, 2015, 2020)
HERE = Path(__file__).resolve().parent
FIELDS = "NUM_POSTE;NOM_USUEL;LAT;LON;ALTI;AAAAMM;RR;QRR;NBRR;RR_ME".split(";")
COLUMNS = [s for s in FIELDS if s != "NOM_USUEL"]


def emit(path, rows):
    """Exclusive creation. Empty strata are represented by zero-count records."""
    rows = list(rows)
    assert rows and all(list(row) == list(rows[0]) for row in rows)
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open("x", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def read(path):
    with Path(path).open(encoding="utf-8", newline="") as src:
        return list(csv.DictReader(src))


def digest(path):
    with path.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()


def project(path):
    """Return the ordered 2010–2024 nine-field projection including empty values."""
    rows = []
    with gzip.open(path, "rb") as src:
        assert next(src).decode("utf-8-sig").split(";")[:10] == FIELDS
        for line in src:
            code, _, lat, lon, height, when, amount, flag, days, estimated, _ = line.split(b";", 10)
            if b"201001" <= when <= b"202412":
                fields = code, lat, lon, height, when, amount, flag, days, estimated
                rows.append(tuple(x.decode("ascii") for x in fields))
    assert rows
    rows.sort()
    return rows


def projected_hash(rows):
    content = "".join(";".join(row) + "\n" for row in rows)
    return hashlib.sha256(content.encode("ascii")).hexdigest()


def document(root, output):
    """Build the input manifest once from a local data.gouv.fr catalog snapshot."""
    catalog = json.loads((root / "catalog.json").read_text())
    assert catalog["license"] == "lov2" and catalog["organization"]["name"] == "Météo-France"
    records = []
    for d in REGIONS:
        target = "MENS_departement_" + d + "_periode_1950-2024"
        resource, = [r for r in catalog["resources"] if r["title"] == target]
        path = root / (d + ".csv.gz")
        assert resource["filesize"] == path.stat().st_size
        records.append(dict(department=d, file=path.name, url=resource["url"],
                            resource_id=resource["id"], updated=resource["last_modified"],
                            bytes=path.stat().st_size, sha256=digest(path),
                            projection_sha256=projected_hash(project(path))))
    emit(output, records)


def records(root, d):
    record, = [r for r in read(HERE / "inputs.csv") if r["department"] == d]
    path = root / record["file"]
    projected = project(path)
    same = digest(path) == record["sha256"]
    if projected_hash(projected) != record["projection_sha256"]:
        raise ValueError(f"{path.name} has a different 2010–2024 projection")
    print(d, "full hash" if same else "identical nine-field projection", len(projected))
    return projected


def schedule(b):
    return [y * 100 + m for y in range(b, b + 5) for m in range(1, 13)]


def distinct(site):
    """Keep one code per horizontal position, retaining elevation for move checks."""
    occupied, out = set(), {}
    for i in sorted(site):
        xy = site[i][:2]
        if xy not in occupied:
            out[i] = site[i]
            occupied.add(xy)
    return out


def cohort(rows, region, block, clean=False):
    dates = schedule(block)
    date_set = set(dates)
    subset = [r for r in rows if int(r[4]) in date_set]
    assert subset and all(r[0].startswith(region) for r in subset)
    assert all(len(r[0]) == 8 and r[0].isdecimal() for r in subset)
    cells = Counter((r[0], r[4]) for r in subset)
    status = Counter()
    coords = defaultdict(set)
    bydate = {t: {} for t in dates}
    for code, lat, lon, height, month, value, q, days, est in subset:
        t = int(month)
        place = float(lat), float(lon), float(height)
        assert all(math.isfinite(x) for x in place)
        assert -90 < place[0] < 90 and -180 <= place[1] <= 180
        coords[code].add(place)
        status["with_est"] += bool(est)
        status["both_values"] += bool(est and value)
        if cells[code, month] != 1:
            status["duplicate_rows"] += 1
        elif not value or float(value) < 0:
            status["absent_or_negative"] += 1
        elif q not in ("0", "1"):
            assert q in ("2", "9")
            status["q" + q] += 1
        elif not days or int(days) != calendar.monthrange(*divmod(t, 100))[1]:
            status["partial"] += 1
        else:
            status["with_est_eligible"] += bool(est)
            if clean and est:
                continue
            assert math.isfinite(float(value))
            bydate[t][code] = (*place, float(value))
            status["q" + q] += 1
            status["eligible_zero"] += float(value) == 0
    complete = set.intersection(*(set(bydate[t]) for t in dates))
    stable = {i:bydate[dates[0]][i] for i in complete if len(coords[i]) == 1}
    keys = list(distinct(stable))
    repeated = len(keys) - len({tuple(bydate[t][i][3] for t in dates) for i in keys})
    lost = sum(len(rec)-len(distinct(rec)) for rec in bydate.values())
    inventory = dict(department=region, start=block, check="no_est" if clean else "original",
                     rows=len(subset), ids=len(coords), absent_keys=60*len(coords)-len(cells),
                     duplicate_rows=status["duplicate_rows"], with_est=status["with_est"],
                     both_values=status["both_values"], eligible_with_est=status["with_est_eligible"],
                     absent_or_negative=status["absent_or_negative"], q9=status["q9"], q2=status["q2"],
                     partial=status["partial"], eligible_q0=status["q0"], eligible_q1=status["q1"],
                     eligible_zero=status["eligible_zero"], changed_location=sum(len(v)>1 for v in coords.values()),
                     complete=len(complete), stable=len(stable), roster=len(keys), equal_vectors=repeated,
                     monthly_colocations=lost)
    assert sum(status[k] for k in ("duplicate_rows", "absent_or_negative", "q9", "q2",
                                    "partial", "q0", "q1")) + clean * status["with_est_eligible"] == len(subset)
    return inventory, keys, bydate


if __name__ == "__main__":
    import sys
    document(Path(sys.argv[1]), Path(sys.argv[2]))
