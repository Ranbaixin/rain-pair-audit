# Copyright 2026 Ran Baixin. Developed with OpenAI Codex (GPT-6).
# SPDX-License-Identifier: Apache-2.0
"""Recompute the calendar identities and holdout controls from public files."""

import argparse
import math
import sys
from collections import Counter, defaultdict
from fractions import Fraction as Q
from functools import lru_cache
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from network import PHASES, arff, estimator, load, panel, read

KEYS = {"month": (2,), "date": (0, 2), "station_month": (1, 2)}


def folds(folder, n):
    f = [-1]*n
    rows = [set() for _ in range(10)]
    status = [set() for _ in range(10)]
    for mode, row, rep, slot in arff(folder / "splits-168889.arff"):
        i, a = int(row), int(slot)
        assert mode in ("TEST", "TRAIN") and rep == "0" and 0 <= a < 10
        assert 0 <= i < n and i not in rows[a]
        rows[a].add(i)
        if mode == "TEST":
            assert f[i] == -1
            f[i] = a
        status[a].add(mode)
    assert min(f) == 0 and all(len(r) == n for r in rows)
    assert all(m == {"TEST", "TRAIN"} for m in status)
    return f


def by_key(data, fields, f, ref):
    values = [r[-1] for r in data]
    keys = [tuple(r[i] for i in fields) for r in data]
    members = defaultdict(list)
    for i, key in enumerate(keys):
        members[key].append(i)
    lookup = {}
    observed = expected = x2 = y2 = Q(0)
    negative = 0
    for key, indices in members.items():
        n = len(indices)
        count = Counter(f[i] for i in indices)
        total = Counter()
        for i in indices:
            total[f[i]] += values[i]
        s = sum(total.values())
        mean = Q(s, n)
        lookup[key] = s, n, total, count
        pred = {a: Q(s-total[a], n-count[a]) for a in count}
        pbar = sum(count[a]*pred[a] for a in count)/n
        centered = [(values[i]-mean, pred[f[i]]-pbar) for i in indices]
        actual = sum(y*p for y, p in centered)
        theory = -sum((total[a]-count[a]*mean)**2/(n-count[a]) for a in count)
        assert actual == theory <= 0
        assert (actual == 0) == all(total[a]*n == count[a]*s for a in count)
        negative += int(actual < 0)
        observed += actual
        expected += theory
        y2 += sum(y*y for y, p in centered)
        x2 += sum(p*p for y, p in centered)
    assert expected == observed
    assert len(members) == int(ref["keys"]) and negative == int(ref["n_negative"])
    assert len(members)-negative == int(ref["n_zero"])
    assert abs(float(expected/len(data))-float(ref["covariance"])) < 1e-8
    assert abs(float(expected)/math.sqrt(float(x2*y2))-float(ref["centered_corr"])) < 1e-10
    print(ref["method"], len(members), negative, "exact cell identities verified")

    @lru_cache(maxsize=90000)
    def cell(key, a, g):
        s, n, t, c = lookup[key]
        return s-t[a]-(t[g] if a != g else 0), n-c[a]-(c[g] if a != g else 0)

    def prediction(i, j, mode):
        a, b = f[i], f[j]
        u, v = cell(keys[i], a, b if mode == "union" else a)
        if mode == "remove_partner" and a != b and keys[i] == keys[j]:
            u, v = u-values[j], v-1
        assert v > 0
        return u, v

    return prediction


def controls(phase, data, coords, f, models, reference):
    ids, y, _, dist = panel(data, coords, phase)
    n = len(ids)

    @lru_cache(maxsize=None)
    def weighted(t, i, a, b):
        dropped = {j for j in range(n) if f[ids[j][t]] in (a, b)}
        coeff = estimator(dist, i, dropped)
        return math.fsum(w*y[j][t] for j, w in coeff)

    results = defaultdict(Counter)
    for a, b in combinations(range(n), 2):
        for t, (i, j) in enumerate(zip(ids[a], ids[b], strict=True)):
            group = "same_fold" if f[i] == f[j] else "different_fold"
            d = y[a][t]-y[b][t]
            for model in (*models, "idw4"):
                for mode in ("official_fold", "union", "remove_partner"):
                    if model == "idw4":
                        if mode == "remove_partner":
                            continue
                        union = mode == "union"
                        x = weighted(t, a, f[i], f[j] if union else f[i])
                        z = weighted(t, b, f[j], f[i] if union else f[j])
                        delta = int(x-z > 1e-9)-int(z-x > 1e-9)
                    else:
                        u, v = models[model](i, j, mode)
                        p, q = models[model](j, i, mode)
                        delta = int(u*q > p*v)-int(u*q < p*v)
                        x, z = u/v, p/q
                        if mode == "union" and model != "station_month":
                            assert delta == 0
                    s = results[model, mode, group]
                    s["n"] += 1
                    s["strict"] += int(d != 0)
                    s["correct"] += int(d*delta > 0)
                    s["wrong"] += int(d*delta < 0)
                    s["ties"] += int(d != 0 and delta == 0)
                    s["gap2"] += abs(d)-d*delta
                    s["abs2"] += abs(y[a][t]-x)+abs(y[b][t]-z)
    first = 0
    for row in reference:
        if row["phase"] != phase:
            continue
        key = row["method"], row["mode"]
        if row["group"] == "all":
            s = results[key+("same_fold",)] + results[key+("different_fold",)]
        else:
            s = results[key+(row["group"],)]
        for name in ("n", "strict", "correct", "wrong", "ties"):
            assert s[name] == int(row[name])
        assert abs(s["gap2"]/(2*s["n"])-float(row["shortfall"])) < 1e-8
        assert abs(s["abs2"]/(2*s["n"])-float(row["mae"])) < 1e-8
        first += 1
    assert first == 33
    print(phase, first, "individual, partner and joint rows validated")


def tie_audit(phase, data, coords):
    # Elementary symmetric polynomial of the observed-value multiplicities.
    _, real, _, _ = panel(data, coords, phase)
    distinct = 0
    for column in zip(*real, strict=True):
        coeff = [1]+[0]*6
        for size in Counter(column).values():
            for j in range(6, 0, -1):
                coeff[j] += size*coeff[j-1]
        distinct += coeff[6]
    total = len(real[0])*math.comb(len(real), 6)
    print(phase, "six distinct observations", distinct, "of", total, "block-dates")


def run(folder, companion):
    if not __debug__:
        raise SystemExit("Do not disable assertions.")
    data, coords = load(folder, companion)
    f = folds(folder, len(data))
    ref = read(companion / "results" / "official" / "identity.csv")
    checks = read(companion / "results" / "followup" / "joint_folds.csv")
    assert len(ref) == 3 and len(checks) == 99
    models = {r["method"]: by_key(data, KEYS[r["method"]], f, r) for r in ref}
    for phase in PHASES:
        controls(phase, data, coords, f, models, checks)
        tie_audit(phase, data, coords)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("public_inputs", type=Path)
    parser.add_argument("companion_folder", type=Path)
    arg = parser.parse_args()
    run(arg.public_inputs, arg.companion_folder)
