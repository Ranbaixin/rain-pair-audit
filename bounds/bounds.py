# Copyright 2026 Ran Baixin. Developed with OpenAI Codex (GPT-6).
# SPDX-License-Identifier: Apache-2.0
"""Whole-panel allocation bounds for ranking and shortfall. CPython 3.11+."""

import argparse
import math
import sys
from collections import Counter
from functools import lru_cache
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geometry import A, E, M, blocks, geometry, independent_vertices, vertices
from network import PHASES, forecasts, load, panel, publish, read

METHODS = ("mean", "idw4")
METRICS = ("order", "shortfall")


def index_scores(obs, pred):
    n, length = len(obs), len(obs[0])
    states = list(dict.fromkeys(pred.values()))
    positions = {p: i for i, p in enumerate(states)}
    code = {k: positions[p] for k, p in pred.items()}
    actual = {(i, j): tuple(x-y for x, y in zip(obs[i], obs[j], strict=True))
              for i, j in combinations(range(n), 2)}
    strict = sum(d != 0 for a in actual.values() for d in a)

    @lru_cache(maxsize=220000)
    def compare(i, j, left, right):
        wins = cost = 0
        for d, x, y in zip(actual[i, j], states[left], states[right], strict=True):
            if d == 0:
                continue
            diff = x-y
            if abs(diff) <= 1e-9:
                assert abs(diff) <= 1e-10
                wins += 1
                cost += abs(d)
            elif (d > 0) == (diff > 0):
                assert abs(diff) > 1e-8
                wins += 2
            else:
                assert abs(diff) > 1e-8
                cost += 2*abs(d)
        return wins, cost

    def lookup(i, j, u, v):
        return compare(i, j, code[i, u], code[j, v])

    return lookup, (strict, len(actual)*length)


def controls(label, obs, pred, score, denom, ref):
    n, length = len(obs), len(obs[0])
    same = [0, 0]
    exchange = [0, 0]
    for i, j in combinations(range(n), 2):
        a, b = score(i, j, j, i)
        same[0] += a
        same[1] += b
        for k in range(n):
            if k != i and k != j:
                a, b = score(i, j, k, k)
                exchange[0] += a
                exchange[1] += b
    mae = math.fsum(abs(x-y) for (i, u), v in pred.items()
                    for x, y in zip(obs[i], v, strict=True))/(n*(n-1)*length)
    phase, rule, timing = label.values()
    record = {**label, "all": denom[1], "strict": denom[0], "mae": f"{mae:.9f}"}
    for mode, raw, mult in (("joint", same, 1), ("third", exchange, n-2)):
        expected = ref[phase, rule, timing, mode]
        assert math.isclose(mae, float(expected["mae"]), abs_tol=1e-8)
        for k, name in enumerate(METRICS):
            value = raw[k]/(2*mult*denom[k])
            assert abs(value-float(expected[name])) < 1e-8
            record[mode+"_"+name] = f"{value:.10f}"
    return record, same


def get_controls(companion):
    src = companion / "results"
    ref = {}
    for r in read(src / "followup" / "exchange.csv"):
        if r["method"] == "idw4" and r["group"] == "all":
            ref[r["phase"], "idw4", r["timing"], r["mode"]] = r
    for phase in PHASES:
        for r in read(src / phase / "scores.csv"):
            if r["method"] == "matched" and r["group"] == "all" and r["network"] == "bmd":
                m = "joint" if r["mode"] == "joint" else "third"
                ref[phase, "mean", r["timing"], m] = r
    assert len(ref) == 24
    return ref


def block_scores(block, score, mean_now):
    matrix = []
    grouped = [[], []]
    for i, j in E:
        a, b = block[i], block[j]
        points = [score(a, b, block[t[i]], block[t[j]]) for t in A]
        matrix.append(points)
        for k in range(2):
            samples = [v[k] for v in points]
            exposure = [v if (i, j) in m else 0 for v, m in zip(samples, M, strict=True)]
            assert vertices(exposure) == [6*score(a, b, b, a)[k]]*12
            grouped[k].append(vertices(samples))
    for k in range(2):
        totals = [sum(r[h][k] for r in matrix) for h in range(15)]
        val = vertices(totals)
        assert val == [sum(x) for x in zip(*grouped[k], strict=True)]
        if k == 0 and mean_now:
            strict = sum(score(block[i], block[j], block[j], block[i])[0] for i, j in E)
            assert max(totals) <= strict
        yield val, sum(map(min, grouped[k])), sum(map(max, grouped[k])), 2*sum(totals)


def evaluate(label, score, denom, design, saved, same):
    weights, lam = design
    rec = [Counter(), Counter()]
    phase, rule, timing = label.values()
    for b, w in weights.items():
        for k, (values, low, high, average) in enumerate(
                block_scores(b, score, rule == "mean" and timing == "same")):
            o = rec[k]
            assert low <= min(values) <= average <= max(values) <= high
            a = min(range(12), key=values.__getitem__)
            z = max(range(12), key=values.__getitem__)
            if phase == "pilot":
                saved[rule, timing, b, k] = a, z
            if phase == "later":
                i, j = saved[rule, timing, b, k]
                o["pilot_lower"] += w*values[i]
                o["pilot_upper"] += w*values[j]
            for key, value in (
                    ("uniform", average), ("common_min", values[a]), ("common_max", values[z]),
                    ("pair_min", low), ("pair_max", high), ("five_min", min(values[:6])),
                    ("five_max", max(values[:6]))):
                o[key] += w*value
            o["blocks_vary"] += int(values[a] != values[z])
            o["blocks_ten_min"] += int(a >= 6)
            o["blocks_ten_max"] += int(z >= 6)
            o["blocks_conflict_min"] += int(low < values[a])
            o["blocks_conflict_max"] += int(high > values[z])
    for k, o in enumerate(rec):
        div = 60*lam*denom[k]
        cmp = {**label, "metric": METRICS[k]}
        raw = {**cmp, "divisor": div}
        fmt = {**cmp}
        for key in ("pair_min", "common_min", "uniform", "common_max", "pair_max",
                    "five_min", "five_max", "pilot_lower", "pilot_upper"):
            if key.startswith("pilot") and phase != "later":
                raw[key] = fmt[key] = ""
                continue
            raw[key] = o[key]
            fmt[key] = f"{o[key]/div:.10f}"
        # The same-fold contribution in the whole-population unconditional score
        # is exactly one fifth of that under joint exclusion.
        raw["within_contribution"] = 6*lam*same[k]
        diag = {**cmp, "unique_blocks": len(weights), "pair_multiplicity": lam}
        for key in ("blocks_vary", "blocks_ten_min", "blocks_ten_max",
                    "blocks_conflict_min", "blocks_conflict_max"):
            diag[key] = o[key]
        yield fmt, raw, diag


def run(folder, companion, out=None):
    if not __debug__:
        raise SystemExit("Do not disable assertions.")
    if out is not None:
        out.mkdir()
    geometry()
    independent_vertices()
    designs = {n: blocks(n) for n in (32, 33)}
    data, coords = load(folder, companion)
    saved, ref = {}, get_controls(companion)
    results, ratios, diag, refs = [], [], [], []
    for phase in PHASES:
        _, obs, prev, dist = panel(data, coords, phase)
        for rule in METHODS:
            for timing, x in (("same", obs), ("previous", prev)):
                label = dict(phase=phase, rule=rule, timing=timing)
                pred = forecasts(dist, x, rule)
                score, denom = index_scores(obs, pred)
                control, same = controls(label, obs, pred, score, denom, ref)
                refs.append(control)
                for fmt, raw, stats in evaluate(label, score, denom, designs[len(obs)], saved, same):
                    results.append(fmt)
                    ratios.append(raw)
                    diag.append(stats)
                    print(*list(fmt.values())[:9], flush=True)
    for name, table in (("bounds", results), ("exact", ratios), ("blocks", diag), ("controls", refs)):
        publish(name + ".csv", table, out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("public_inputs", type=Path)
    parser.add_argument("companion_folder", type=Path)
    parser.add_argument("--new-output", type=Path)
    arg = parser.parse_args()
    run(arg.public_inputs, arg.companion_folder, arg.new_output)
