"""Offline aggregate checks for When separately hidden stations rank worse in pairs.

Python 3.10 or newer, standard library. Copyright 2026 Ran Baixin.
SPDX-License-Identifier: Apache-2.0
Developed with OpenAI Codex (GPT-6). This checker reads only summary CSVs.
No input observations, product code, fitted estimators or network needed.
"""

import csv
from collections import Counter, defaultdict
from fractions import Fraction as F
from itertools import combinations, combinations_with_replacement, permutations, product
from math import comb, fsum, gcd, isclose
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PHASES = {"pilot": (33, 2009, 3), "later": (33, 2012, 4), "roster": (32, 2016, 1)}
YEARS = (2010, 2015, 2020)
DEPTS = ("29", "67", "74", "83", "974")
MODELS = ("month", "station_month", "date")
SPLITS = ("all", "same_fold", "different_fold")
CORE = ("idw4", "idw8", "mean4", "nearest")
VISITED = set()


def records(path):
    VISITED.add(path)
    with (ROOT / (path + ".csv")).open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert rows and all(None not in r for r in rows)
    return rows


def index(path, fields, length=None):
    keys = fields.split()
    data = records(path)
    rows = {tuple(r[t] for t in keys): r for r in data}
    assert len(rows) == len(data) and (length is None or len(rows) == length), path
    return rows


def numbers(r, keys):
    return tuple(int(r[key]) for key in keys.split())


def close(a, b):
    assert isclose(float(a), float(b), abs_tol=1e-9, rel_tol=1e-11), (a, b)


def within(r, **vals):
    for k, x in vals.items():
        assert r[k] == str(x), (r, k, x)


def partition(total, parts, counts, means):
    for key in counts.split():
        assert int(total[key]) == sum(int(t[key]) for t in parts)
    for key in means.split():
        if key in total:
            # Point errors and selection losses use every case, even equal outcomes.
            close(int(total["n"]) * float(total[key]), fsum(int(t["n"]) * float(t[key]) for t in parts))


def score(r):
    n, s, a, b, c = numbers(r, "n strict correct wrong ties")
    assert n >= s == a + b + c > 0 and min(a, b, c) >= 0
    close(r["order"], F(2 * a + c, 2 * s))
    assert float(r["shortfall"]) >= 0
    if "mae" in r:
        assert float(r["mae"]) >= 0


def sum_scores(main, parts):
    partition(main, parts, "n strict correct wrong ties", "mae shortfall")


def repeat_score(r, s, copies=1):
    for field in "n strict correct wrong ties".split():
        assert int(r[field]) == copies * int(s[field]), (r, s, field)
    for field in ("order", "shortfall", "mae"):
        if field in r and field in s:
            close(r[field], s[field])


def official():
    path = "network/results/official/"
    arms = index(path + "scores", "method scope", 12)
    ids = index(path + "identity", "method", 3)
    folds = index(path + "folds", "method fold", 30)
    exposure = index(path + "exposure", "fold", 10)
    pairs = index(path + "ordering", "method scope comparison", 27)
    for r in pairs.values():
        score(r)
    for r in exposure.values():
        n = int(r["n_test"])
        within(r, n_train=16755 - n, seen_station_month=n, other_station_same_date=n)
        assert int(r["prior_station_month"]) <= n and int(r["future_station_month"]) <= n
    for field, count in (
        ("n_test", 16755),
        ("future_station_month", 16309),
        ("duplicate_training_key", 34),
    ):
        assert sum(int(r[field]) for r in exposure.values()) == count
    for method, groups, zeros, average in zip(
        MODELS, (12, 396, 564), (0, 0, 9), ("102.0200", "85.6553", "87.1780"), strict=True
    ):
        cells = ids[method,]
        within(cells, keys=groups, n_negative=groups - zeros, n_zero=zeros)
        close(cells["covariance"], cells["predicted_covariance"])
        assert float(cells["max_group_abs_error"]) < 1e-6
        assert float(cells["centered_corr"]) < 0
        whole = arms[method, "all"]
        # Fixed public MAE snapshots for runs 10596377, 10596380 and 10596383.
        close(
            whole["mae"],
            {"month": 102.01979220997116, "station_month": 85.65541657604437, "date": 87.17786826120661}[
                method
            ],
        )
        assert float(whole["correlation"]) > 0
        for name, length in (
            ("all", 16755),
            ("no_repeats", 16719),
            ("no_sparse", 16659),
            ("both_filters", 16623),
        ):
            within(arms[method, name], n=length)
        fs = [folds[method, str(j)] for j in range(10)]
        for r in fs:
            within(r, training_keys=groups, n=exposure[r["fold"],]["n_test"])
            assert int(r["min_support"]) > 0 and float(r["max_abs_diff"]) < 1e-8
        partition(whole, fs, "n", "mae")
        close(float(whole["rmse"]) ** 2, fsum(float(r["rmse"]) ** 2 * int(r["n"]) for r in fs) / 16755)
        assert f"{fsum(float(t['mae']) for t in fs) / 10:.4f}" == average
        for scope in ("all", "later", "no_repeats"):
            a, b, c = (pairs[method, scope, grp] for grp in SPLITS)
            sum_scores(a, (b, c))
            if method != "station_month":
                assert b["strict"] == b["ties"]
            if scope == "all":
                within(a, n=244348, strict=215660)
        if method == "date":
            within(pairs[method, "all", "same_fold"], ties=21555)
    return pairs


def network():
    official_pairs = official()
    path = "network/results/"
    joints = index(path + "followup/joint_folds", "phase method mode group", 99)
    swap = index(path + "followup/exchange", "phase timing method mode group", 144)
    margin = index(path + "followup/margins", "phase timing method", 24)
    for t in (*joints.values(), *swap.values()):
        score(t)
    result = {}
    for phase, (n, first, years) in PHASES.items():
        base = path + phase + "/"
        sites = {"bmd": n, "unambiguous": n - 3, "common_bmd": 31, "common_isd": 31}
        rows = index(base + "scores", "network timing method mode group")
        geo = index(base + "network", "network k", 12)
        drops = index(base + "jackknife", "network timing method measure", 120)
        for r in rows.values():
            score(r)
        assert len(rows) == 16 * (4 * (7 + years) + 5 + years)
        calendar = [str(first + i) for i in range(years)]
        for g, timing, model in product(sites, ("same", "previous"), (*CORE, "matched")):
            count = sites[g]
            k = {"nearest": 1, "idw4": 4, "mean4": 4, "idw8": 8, "matched": count - 2}[model]
            for mode in ("joint", "separate"):
                block = {row[-1]: t for row, t in rows.items() if row[:-1] == (g, timing, model, mode)}
                allrow = block["all"]
                within(allrow, phase=phase, k=k, n_sites=count, n=12 * years * comb(count, 2))
                sum_scores(allrow, [block[y] for y in calendar])
                sum_scores(allrow, [block["near"], block["far"]])
                assert int(block["positive"]["n"]) <= int(allrow["n"])
                if model != "matched":
                    z = geo[g, str(k)]
                    within(z, n=count)
                    within(block["both"], n=12 * years * int(z["mutual_pairs"]))
                    within(block["near"], n=12 * years * int(z["nearby_pairs"]))
                    sum_scores(allrow, [block[u] for u in ("both", "one", "none")])
                    # Every directed link contributes in exactly one pair.
                    assert 2 * int(block["both"]["n"]) + int(block["one"]["n"]) == 12 * years * k * count
                    repeat_score(block["none"], rows[g, timing, model, "joint", "none"])
                    if timing == "same" and mode == "separate" and k == 1:
                        within(block["both"], correct=0, ties=0)
            a, b = (rows[g, timing, model, v, "all"] for v in ("separate", "joint"))
            if model == "matched":
                close(a["mae"], b["mae"])
                close(b["order"], 0.5)
                if timing == "same":
                    within(a, correct=0, ties=0)
                    close(a["shortfall"], 2 * float(b["shortfall"]))
            elif timing == "same":
                assert float(a["mae"]) < float(b["mae"])
                assert float(a["order"]) < float(b["order"])
                assert float(a["shortfall"]) > float(b["shortfall"])
            for measure in ("mae", "order", "shortfall"):
                z = drops[g, timing, model, measure]
                within(z, n_drops=count)
                assert sum(numbers(z, "negative zero positive")) == count
                diff = float(a[measure]) - float(b[measure])
                assert float(z["low"]) - 1e-9 <= diff <= float(z["high"]) + 1e-9
        for method in (*MODELS, "idw4"):
            for mode in ("official_fold", "union", "remove_partner"):
                if method == "idw4" and mode == "remove_partner":
                    continue
                a, b, c = (joints[phase, method, mode, s] for s in SPLITS)
                sum_scores(a, (b, c))
                repeat_score(b, joints[phase, method, "official_fold", "same_fold"])
                if method in ("month", "date") and mode == "union":
                    close(a["order"], 0.5)
                if method == "station_month" and mode == "remove_partner":
                    repeat_score(a, joints[phase, method, "official_fold", "all"])
                if phase == "later" and mode == "official_fold" and method in MODELS:
                    repeat_score(a, official_pairs[method, phase, "all"])
        for timing, method in product(("same", "previous"), CORE):
            k = (phase, timing, method)
            r = margin[k]
            within(
                r,
                station_count=n,
                ordered_pairs=n * (n - 1),
                each_frequency=n - 2,
                min_frequency=n - 2,
                max_frequency=n - 2,
            )
            assert float(r["max_month_mae_diff"]) < 1e-9
            for group, oldgroup in (("all", "all"), ("mutual", "both"), ("near", "near")):
                a, b = (swap[k + (v, group)] for v in ("third", "joint"))
                within(a, multiple=n - 2, n=b["n"], strict=b["strict"])
                repeat_score(b, rows["bmd", timing, method, "joint", oldgroup], n - 2)
                if group == "all":
                    close(a["mae"], b["mae"])
                    if timing == "same":
                        assert float(a["order"]) < float(b["order"])
                        assert float(a["shortfall"]) > float(b["shortfall"])
        result[phase] = rows
    return result, swap


FCOUNT = "n strict first_ties first_strict_ties first_wins joint_ties joint_strict_ties joint_wins"
FMEANS = "first_mae first_loss joint_mae joint_loss"
BASE_FIELDS = "department start check network timing model stratum"


def verify_observation(r):
    n, strict = numbers(r, "n strict")
    assert 0 <= strict <= n
    if not n:
        assert all(
            r[name] == ""
            for name in (
                *FMEANS.split(),
                "first_order",
                "joint_order",
                "delta_loss",
                "delta_order",
                "delta_mae",
            )
        )
        return
    assert strict
    for label in ("first", "joint"):
        wins, ties, all_ties = numbers(r, f"{label}_wins {label}_strict_ties {label}_ties")
        assert 0 <= ties <= all_ties <= n and 0 <= wins <= strict - ties
        close(r[label + "_order"], F(2 * wins + ties, 2 * strict))
        assert float(r[label + "_loss"]) >= 0 and float(r[label + "_mae"]) >= 0
    for metric in ("mae", "order", "loss"):
        close(r["delta_" + metric], float(r["first_" + metric]) - float(r["joint_" + metric]))
    if r["stratum"] == "neither":
        for metric in ("mae", "order", "loss"):
            close(r["delta_" + metric], 0)


def direction(records, expect):
    counts = tuple(
        sum(bool(direction_value * float(t[name]) > 1e-11) for t in records)
        for name, direction_value in (("delta_mae", -1), ("delta_order", -1), ("delta_loss", 1))
    )
    assert (len(records), *counts[: len(expect) - 1]) == expect, (counts, expect)


def regular_panels(rows):
    blocks = defaultdict(dict)
    for key, r in rows.items():
        verify_observation(r)
        blocks[key[:-1]][key[-1]] = r
    for cells in blocks.values():
        a = cells["all"]
        n = int(a["sites"])
        within(a, n=48 * comb(n, 2))
        partition(a, [cells[j] for j in ("mutual", "one", "neither")], FCOUNT, FMEANS)
        k = {"nearest": 1, "mean4": 4, "inverse4": 4, "inverse8": 8}[a["model"]]
        assert 2 * int(cells["mutual"]["n"]) + int(cells["one"]["n"]) == 48 * k * n
        if a["timing"] == "current" and a["model"] == "nearest":
            within(cells["mutual"], first_wins=0, first_strict_ties=0)


def french():
    arr = defaultdict(list)
    raw = Counter()
    p = "repeat/results/"
    calendar = index(p + "extensions/calendar", "department start stratum metric", 60)
    coverage = index(p + "dated/coverage", "department start", 15)
    changes = index(p + "extensions/changes", "department start", 15)
    strict_sites = index(p + "dated/scores", BASE_FIELDS, 112)
    extras = index(p + "extensions/scores", BASE_FIELDS, 240)
    for panel in (strict_sites, extras):
        regular_panels(panel)
    for start in YEARS:
        year = str(start)
        base = f"{p}{year}/"
        inv = index(base + "inventory", "department check", 6)
        fixed = index(base + "scores", BASE_FIELDS, 348)
        annually = index(base + "years", "department timing year stratum", 80)
        exchange = index(base + "exchange", "department timing stratum", 20)
        rolling = index(base + "rolling", "department check stratum", 12)
        regular_panels(fixed)
        for t in (*annually.values(), *exchange.values(), *rolling.values()):
            verify_observation(t)
        for dept in DEPTS:
            key = dept, year
            full = key + ("original", "full")
            survey = inv[dept, "original"]
            fields = "absent_or_negative q9 q2 partial eligible_q0 eligible_q1"
            assert sum(numbers(survey, fields)) == int(survey["rows"])
            assert int(survey["rows"]) + int(survey["absent_keys"]) == 60 * int(survey["ids"])
            within(
                survey,
                duplicate_rows=0,
                monthly_colocations=0,
                equal_vectors=0,
                eligible_q0=0,
                changed_location=0,
            )
            raw.update(
                {
                    k: int(survey[k])
                    for k in ("rows " + fields + " eligible_zero eligible_with_est").split()
                }
            )
            size = int(survey["roster"])
            primary = fixed[full + ("current", "inverse4", "all")]
            within(primary, sites=size)
            arr["windows"].append(primary)
            arr["one"].append(fixed[full + ("current", "inverse4", "one")])
            for g in ("near10", "high250"):
                r = fixed[full + ("current", "inverse4", g)]
                if int(r["n"]):
                    arr[g].append(r)
            for g in ("nearest", "mean4", "inverse8"):
                arr[g].append(fixed[full + ("current", g, "all")])
            for j in range(1, 5):
                arr["rebuild"].append(
                    fixed[key + ("original", f"omit_{j}", "current", "inverse4", "all")]
                )
            for t, sub in product(("current", "previous"), ("all", "mutual")):
                r = fixed[full + (t, "inverse4", sub)]
                parts = [annually[dept, t, str(i), sub] for i in range(start + 1, start + 5)]
                partition(r, parts, FCOUNT, FMEANS)
                if t == "current" and sub == "all":
                    arr["year"].extend(parts)
                z = exchange[dept, t, sub]
                within(z, sites=size, multiplicity=size - 2)
                for metric in ("n", "strict", "joint_wins", "joint_strict_ties", "joint_ties"):
                    assert int(z[metric]) == (size - 2) * int(r[metric])
                for metric in ("joint_loss", "joint_mae", "joint_order"):
                    close(z[metric], r[metric])
                if sub == "all":
                    close(z["delta_mae"], 0)
                if t != "current":
                    continue
                for metric in ("order", "loss"):
                    w = calendar[key + (sub, metric)]
                    sign = 1 if metric == "loss" else -1
                    within(w, denominator=r["n" if metric == "loss" else "strict"])
                    close(w["aligned"], sign * float(r["delta_" + metric]))
                    a, b, c, h = (
                        float(w[k]) for k in ("aligned", "all_mean", "covariance", "different_mean")
                    )
                    close(a, b + c)
                    close(h, b - c / 3)
                    assert 0 < float(w["min_9"]) <= h + 1e-10 < float(w["max_9"]) + 2e-10 < a
                    assert float(w["min_24"]) <= min(h, b) + 1e-10 and float(w["max_24"]) + 1e-10 >= a
                if start == 2020:
                    arr["latest_" + sub].append(r)
                    if sub == "all":
                        arr["third"].append(z)
                        arr["lag"].append(fixed[full + ("previous", "inverse4", "all")])
            a = rolling[dept, "original", "all"]
            assert (
                int(a["minimum_past"]) >= 10
                and int(a["months"]) == 48
                and int(a["opportunities"]) <= int(a["past_readings"])
            )
            if start == 2020:
                arr["rolling"].append(a)
            cov = coverage[key]
            within(cov, roster=size)
            assert sum(numbers(cov, "unresolved multiple gap coordinate altitude accepted")) == size
            keep = int(cov["accepted"])
            check_key = key + ("dated", "full", "current", "inverse4", "all")
            if keep >= 10:
                within(strict_sites[check_key], sites=keep)
                arr["dated"].append(strict_sites[check_key])
            else:
                assert key == ("29", "2020") and keep == 6 and check_key not in strict_sites
            z = changes[key]
            s = int(z["sites"])
            assert sum(numbers(z, "to_1m to_10m to_100m to_1km over_1km")) == s
            assert sum(numbers(z, "retained changed")) == int(z["edges"]) == 4 * s
            for kind in ("history", "catalog"):
                r = extras[key + (kind, "full", "current", "inverse4", "all")]
                within(r, sites=s)
                if start == 2020:
                    arr[kind].append(r)
                    within(z, changed=0)
        if start == 2010:
            assert (
                float(fixed["67", year, "original", "full", "current", "inverse4", "all"]["delta_mae"])
                > 0
            )
        if start == 2015:
            close(annually["67", "previous", "2019", "all"]["delta_order"], 0)
            r = annually["83", "previous", "2016", "all"]
            assert float(r["delta_loss"]) < 0 and float(r["delta_order"]) < 0
        if start == 2020:
            r = annually["83", "previous", "2022", "all"]
            assert float(r["delta_loss"]) > 0 and float(r["delta_order"]) > 0
            r = fixed["974", year, "no_est", "full", "current", "inverse4", "all"]
            within(r, sites=53)
            assert float(r["delta_order"]) < 0
    assert [
        raw[k]
        for k in (
            "rows absent_or_negative q9 q2 partial eligible_q1 eligible_zero eligible_with_est"
        ).split()
    ] == [44405, 1974, 509, 21, 742, 41159, 209, 4]
    assert tuple(
        sum(int(r[k]) for r in coverage.values())
        for k in ("roster", "multiple", "coordinate", "altitude")
    ) == (523, 42, 74, 1)
    assert sum(int(r["accepted"]) for r in coverage.values() if r["start"] == "2020") == 126
    assert sum(int(r["edges"]) for r in changes.values() if r["start"] == "2020") == 548
    assert tuple(sum(int(t[k]) for t in arr["latest_all"]) for k in ("sites", "n", "strict")) == (
        144,
        119376,
        119167,
    )
    for key, expected in {
        "windows": (15, 14, 15),
        "year": (60, 57, 60),
        "rebuild": (60, 58, 60),
        "latest_all": (5, 5, 5, 5),
        "latest_mutual": (5, 5, 5, 5),
        "third": (5, 0, 5, 5),
        "rolling": (5, 4, 5),
        "lag": (5, 4, 5),
        "dated": (14, 14, 14),
        "history": (5, 5, 5),
        "near10": (14, 13, 14),
        "high250": (13, 8, 12),
        "nearest": (15, 12, 15),
        "mean4": (15, 14, 15),
        "inverse8": (15, 15, 15),
        "one": (15, 11, 15),
    }.items():
        direction(arr[key], expected)


V = tuple(range(6))
EDGES = tuple(combinations(V, 2))


def matchings(vertices):
    if not vertices:
        yield frozenset()
        return
    x = vertices[0]
    for y in vertices[1:]:
        for rest in matchings(tuple(t for t in vertices[1:] if t != y)):
            yield rest | {(x, y)}


def resolutions(remaining, all_matchings):
    if not remaining:
        yield frozenset()
        return
    pivot = min(remaining)
    for j, matching in enumerate(all_matchings):
        if pivot in matching and matching <= remaining:
            for rest in resolutions(remaining - matching, all_matchings):
                yield rest | {j}


def sign(x):
    return (x > 0) - (x < 0)


def mean_scores(y, pairs):
    # Twice the rank credit and twice the loss on the 15 comparisons.
    f = [0] * 6
    for a, b in pairs:
        f[a] = f[b] = -y[a] - y[b]
    credits, losses = [], []
    for i, j in EDGES:
        gap = y[i] - y[j]
        p = sign(f[i] - f[j])
        credits.append(abs(sign(gap)) + p * sign(gap))
        losses.append(abs(gap) - p * gap)
    assert sum(credits) <= sum(y[i] != y[j] for i, j in EDGES)
    expected = sum(abs(y[i] - y[j]) for i, j in EDGES)
    for (a, b), (c, d) in combinations(pairs, 2):
        expected += 2 * abs(y[a] + y[b] - y[c] - y[d])
    assert sum(losses) == expected
    return credits, losses


def six():
    ms = tuple(matchings(V))
    res = tuple(resolutions(frozenset(EDGES), ms))
    assert len(ms) == len(set(ms)) == 15 and len(res) == len(set(res)) == 6
    assert all(len(a & b) == 1 for a, b in combinations(res, 2))
    dual = [tuple(i for i, r in enumerate(res) if j in r) for j in range(15)]
    assert set(dual) == set(EDGES)
    schedules = res + tuple(frozenset(range(15)) - r for r in res)
    for e in EDGES:
        triple = [i for i, mat in enumerate(ms) if e in mat]
        assert len(triple) == 3
        for r in schedules:
            assert 5 * len(r.intersection(triple)) == len(r)
    assert {frozenset(dual[j] for j, mat in enumerate(ms) if e in mat) for e in EDGES} == set(ms)
    credits = [sum(mean_scores(V, mat)[0]) for mat in ms]
    sums = [sum(credits[i] for i in r) for r in res]
    assert sorted(sums) == [43] * 3 + [47] * 3 and sum(credits) == 135
    for r in schedules:
        total = sum(credits[j] for j in r)
        upper = sum(sums[a] == sums[b] == 47 for a, b in (dual[j] for j in r))
        lower = sum(sums[a] == sums[b] == 43 for a, b in (dual[j] for j in r))
        assert 5 * total == 43 * len(r) + 10 * upper == 47 * len(r) - 10 * lower
    for y in combinations(range(9), 6):
        assert [sum(mean_scores(y, mat)[0]) for mat in ms] == credits
    for y in combinations_with_replacement(range(6), 6):
        for mat in ms:
            mean_scores(y, mat)
    for metric, expected in enumerate(((43, 47, 31, 57), (259, 271, 241, 293))):
        vals = [mean_scores(V, mat)[metric] for mat in ms]
        costs = [[F(sum(vals[j][i] for j in r), 2 * len(r)) for i in range(15)] for r in schedules]
        together = [10 * fn(map(sum, costs)) for fn in (min, max)]
        apart = [10 * sum(map(fn, zip(*costs, strict=True))) for fn in (min, max)]
        assert (*together, *apart) == expected
    # Larger folds can exceed 1/2 despite negative centered association.
    y = (0, 1, 100, 10, 11, 12)
    predictions = (F(11),) * 3 + (F(101, 3),) * 3
    avg = F(sum(y), 6)
    g = sum(F(t) - avg for t in y[:3])
    assert sum((t - avg) * p for t, p in zip(y, predictions, strict=True)) == -2 * g * g / 3 < 0
    assert sum(1 + sign(y[i] - y[j]) * sign(predictions[i] - predictions[j]) for i, j in EDGES) == 18
    for mismatch in (False, True):
        perms = [p for p in permutations(range(4)) if not mismatch or all(i != p[i] for i in range(4))]
        assert len(perms) == (9 if mismatch else 24)
        for i, j in product(range(4), repeat=2):
            assert sum(p[i] == j for p in perms) == ((3 if i != j else 0) if mismatch else 6)


def weighted_design(n):
    # Combinatorial construction on anonymous modular labels.
    seeds = {
        33: [((0, 1, 2, 3, 4, 12), 15), ((0, 3, 6, 9, 12, 15), 1)],
        32: [((0, 1, 2, 3, 4, 8), 26), ((0, 1, 2, 16, 17, 18), 4), ((0, 4, 8, 16, 20, 24), 1)],
    }
    counts, blocks = Counter(), set()
    for seed, weight in seeds[n]:
        for a, b in product(range(n), repeat=2):
            if gcd(a, n) == 1:
                block = frozenset((a * x + b) % n for x in seed)
                blocks.add(block)
                assert len(block) == 6
                for i, j in combinations(block, 2):
                    counts[min(i, j), max(i, j)] += weight
    assert len(counts) == comb(n, 2) and len(set(counts.values())) == 1
    return len(blocks), counts[0, 1]


def bounds(panels, exchange):
    path = "bounds/tables/"
    columns = "phase rule timing"
    controls = index(path + "controls", columns, 12)
    columns += " metric"
    blocks = index(path + "blocks", columns, 24)
    exact = index(path + "exact", columns, 24)
    readable = index(path + "bounds", columns, 24)
    allsets = index(path + "complete", columns, 4)
    parameters = {n: weighted_design(n) for n in (32, 33)}
    for key, measured in controls.items():
        phase, rule, timing = key
        n = PHASES[phase][0]
        original = "matched" if rule == "mean" else rule
        y = panels[phase]
        joint = y["bmd", timing, original, "joint", "all"]
        third = (
            y["bmd", timing, "matched", "separate", "all"]
            if rule == "mean"
            else (exchange[phase, timing, rule, "third", "all"])
        )
        within(measured, all=joint["n"], strict=joint["strict"])
        close(measured["mae"], joint["mae"])
        close(measured["mae"], third["mae"])
        count, mult = parameters[n]
        for metric in ("order", "shortfall"):
            close(joint[metric], measured["joint_" + metric])
            close(third[metric], measured["third_" + metric])
            size = int(measured["strict" if metric == "order" else "all"])
            row = key + (metric,)
            b, e, label = blocks[row], exact[row], readable[row]
            within(b, unique_blocks=count, pair_multiplicity=mult)
            divisor = 60 * size * mult
            within(e, divisor=divisor)
            close(F(5 * int(e["within_contribution"]), divisor), joint[metric])
            items = (
                "pair_min",
                "common_min",
                "five_min",
                "uniform",
                "five_max",
                "common_max",
                "pair_max",
            )
            values = numbers(e, " ".join(items))
            assert values == tuple(sorted(values))
            for name in (*items, "pilot_lower", "pilot_upper"):
                if name.startswith("pilot") and phase != "later":
                    assert e[name] == label[name] == ""
                    continue
                close(F(int(e[name]), divisor), label[name])
                if name.startswith("pilot"):
                    assert int(e["common_min"]) <= int(e[name]) <= int(e["common_max"])
            for end in ("min", "max"):
                for field, base in (("ten", "five"), ("conflict", "pair")):
                    k = int(b[f"blocks_{field}_{end}"])
                    assert 0 <= k <= int(b["blocks_vary"]) <= count
                    assert (k == 0) == (int(e[base + "_" + end]) == int(e["common_" + end]))
            if row not in allsets:
                continue
            a = allsets[row]
            assert rule == "idw4" and phase in ("later", "roster") and timing == "same"
            lam = comb(n - 2, 4)
            divisor = 60 * size * lam
            within(a, blocks=comb(n, 6), pair_count=lam, divisor=divisor)
            assert 15 * int(a["blocks"]) == comb(n, 2) * lam
            fields = items[1:-1]
            values = numbers(a, " ".join(k + "_raw" for k in fields))
            assert tuple(sorted(values)) == values
            for col in fields:
                close(F(int(a[col + "_raw"]), divisor), a[col])
            end = (float(a["common_min"]), float(a["common_max"]))
            outside = sorted((float(third[metric]), float(joint[metric])))
            assert outside[0] < end[0] <= end[1] < outside[1]
            for x in ("min", "max"):
                count_ten = int(a["needs_ten_" + x])
                assert 0 <= count_ten <= int(a["blocks_vary"]) <= int(a["blocks"])
                assert (count_ten == 0) == (a["five_" + x + "_raw"] == a["common_" + x + "_raw"])
    assert 15 * (comb(33, 6) + comb(32, 6)) == 30206400
    witness = exact["later", "idw4", "previous", "shortfall"]
    assert int(witness["pilot_lower"]) > int(witness["pilot_upper"])
    narrower = allsets["later", "idw4", "same", "order"]
    assert numbers(narrower, "needs_ten_min needs_ten_max") == (56, 26)
    conflict = blocks["later", "idw4", "same", "order"]
    assert numbers(conflict, "blocks_conflict_min blocks_conflict_max") == (220, 220)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions must be enabled.")
    six()
    bounds(*network())
    french()
    assert len(VISITED) == 42
    print("All aggregate checks passed.")
