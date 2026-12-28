# Copyright 2026 Ran Baixin. Developed with OpenAI Codex (GPT-6).
# SPDX-License-Identifier: Apache-2.0
"""Complete six-site designs from double omission contrasts. Offline."""

import argparse
import math
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geometry import PAIR_OF, M, blocks
from network import load, panel, publish, read


def distances_audit(dist, obs):
    """Compute weights using eligible great-circle distances and no block library."""
    n = len(dist)
    out = {}
    active = {}
    for i in range(n):
        nearest = sorted(set(range(n))-{i}, key=dist[i].__getitem__)[:5]
        active[i] = set(nearest[:4])
        for excluded in [None, *nearest[:4]]:
            donors = [v for v in nearest if v != excluded][:4]
            scale = [1/(6371*dist[i][j])**2 for j in donors]
            out[i, excluded] = [sum(w*obs[j][t] for w, j in zip(scale, donors, strict=True))/sum(scale)
                                for t in range(len(obs[0]))]
    return active, out


def interaction(dist, obs):
    n = len(obs)
    active, out = distances_audit(dist, obs)
    C = [[0, 0], [0, 0]]
    first = Counter()
    terms = {}
    strict = 0
    for i, j in combinations(range(n), 2):
        real = [x-y for x, y in zip(obs[i], obs[j], strict=True)]
        strict += sum(d != 0 for d in real)
        left = active[i]-{j}
        right = active[j]-{i}

        def value(u, v, i=i, j=j, real=real):
            x = out[i, u if u in active[i] else None]
            y = out[j, v if v in active[j] else None]
            wins = loss = 0
            for d, a, b in zip(real, x, y, strict=True):
                if d == 0:
                    continue
                correct = int(a > b + 1e-9)-int(b > a + 1e-9)
                wins += 1 + (correct if d > 0 else -correct)
                loss += abs(d)-d*correct
            return wins, loss

        joint = value(j, i)
        base = value(None, None)
        single = {}
        for u in left | right:
            a = value(u, None)
            b = value(None, u)
            single[u] = a, b
            triple = tuple(sorted((i, j, u)))
            for k in range(2):
                first[triple, k] += a[k]+b[k]-2*base[k]
        for k in range(2):
            C[0][k] += joint[k]+4*base[k]
            C[1][k] += sum(a[k]+b[k]-2*base[k] for a, b in single.values())
        for u in left:
            for v in right-{u}:
                both = value(u, v)
                edges = tuple(sorted((tuple(sorted((i, u))), tuple(sorted((j, v))))))
                t = terms.setdefault(edges, [0, 0])
                for k in range(2):
                    t[k] += both[k]-single[u][0][k]-single[v][1][k]+base[k]
    return C, first, {q: s for q, s in terms.items() if any(s)}, (strict, math.comb(n, 2)*len(obs[0]))


def scores_for_blocks(n, terms):
    """Only blocks with an active comparison need memory. Use a six-bit set as key."""
    bits = [1 << i for i in range(n)]
    scores = {}
    positions = {}
    for r, mat in enumerate(M):
        for x, y in mat:
            e = tuple(a for pair in mat if pair != (x, y) for a in pair)
            ranks = tuple(sorted(e).index(i) for i in e)
            positions[x, y, ranks] = PAIR_OF[r]
    assert len(positions) == 45
    for edges, (a, b) in terms.items():
        elements = sum(edges, ())
        q = sorted(elements)
        ranks = tuple(q.index(i) for i in elements)
        mask = sum(bits[i] for i in q)
        pool = [(bits[i], sum(j < i for j in q)) for i in range(n) if i not in q]
        for (p, x), (r, y) in combinations(pool, 2):
            v, w = positions[x, y+1, ranks]
            idx = mask | p | r
            t = scores.get(idx)
            if t is None:
                t = scores[idx] = [0]*12
            t[v] += a
            t[w] += a
            t[v+6] += b
            t[w+6] += b
    print("Sparse four-site terms, blocks touched", len(terms), len(scores), flush=True)
    return scores


def extremes(t):
    # t[r] sums the contributions of the five partitions in resolution r.
    twice = sum(t)
    assert twice % 2 == 0
    s = twice//2
    a, b = min(t), max(t)
    return min(6*a, 3*(s-b)), twice, max(6*b, 3*(s-a)), 6*a, 6*b


def run_once(phase, raw, obs, dist):
    n = len(obs)
    C, first, terms, denominators = interaction(dist, obs)
    all_scores = scores_for_blocks(n, terms)
    small, m = blocks(n)
    lam = math.comb(n-2, 4)
    triple = math.comb(n-3, 3)
    total = math.comb(n, 6)
    names = ("common_min", "uniform", "common_max", "five_min", "five_max")
    for k, metric in enumerate(("order", "shortfall")):
        # Reconstruct the smaller balanced design, with its own triple frequencies.
        original = next(r for r in raw if (r["phase"], r["rule"], r["timing"], r["metric"]) ==
                        (phase, "idw4", "same", metric))
        short = [6*m*C[0][k]]*5
        for S, w in small.items():
            mask = sum(1 << i for i in S)
            v = all_scores.get(mask, [0]*12)
            base = 6*sum(first[q, k] for q in combinations(S, 3))
            for j, a in enumerate(extremes(v[6*k:6*k+6])):
                short[j] += w*(base+a)
        assert 60*m*denominators[k] == int(original["divisor"])
        assert all(short[j] == int(original[a]) for j, a in enumerate(names))
        sums = [6*(lam*C[0][k]+triple*C[1][k])]*5
        vary = extra_min = extra_max = 0
        for v in all_scores.values():
            lo, u, hi, a, b = extremes(v[6*k:6*k+6])
            sums[0] += lo
            sums[1] += u
            sums[2] += hi
            sums[3] += a
            sums[4] += b
            vary += int(lo != hi)
            extra_min += int(lo < a)
            extra_max += int(hi > b)
        # Independent counting. A specified four-site set extends to this many blocks.
        assert sums[1] == (6*(lam*C[0][k]+triple*C[1][k])
                           + 2*math.comb(n-4, 2)*sum(t[k] for t in terms.values()))
        div = 60*lam*denominators[k]
        row = dict(phase=phase, rule="idw4", timing="same", metric=metric,
                   blocks=total, pair_count=lam, blocks_vary=vary,
                   needs_ten_min=extra_min, needs_ten_max=extra_max)
        for name, value in zip(names, sums, strict=True):
            row[name] = f"{value/div:.10f}"
        row["divisor"] = div
        for name, value in zip(names, sums, strict=True):
            row[name+"_raw"] = value
        print(phase, metric, total, *(row[a] for a in names), flush=True)
        yield row


def run(folder, companion, references, out):
    if not __debug__:
        raise SystemExit("Do not disable assertions.")
    data, coords = load(folder, companion)
    raw = read(references / "exact.csv")
    rows = []
    for phase in ("later", "roster"):
        ids, obs, previous, dist = panel(data, coords, phase)
        rows.extend(run_once(phase, raw, obs, dist))
    publish("complete.csv", rows, out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("public_inputs", type=Path)
    parser.add_argument("companion_folder", type=Path)
    parser.add_argument("--append-to-output", type=Path)
    arg = parser.parse_args()
    run(arg.public_inputs, arg.companion_folder,
        arg.append_to_output or Path(__file__).resolve().parent / "tables", arg.append_to_output)
