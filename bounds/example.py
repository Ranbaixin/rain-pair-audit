# Copyright 2026 Ran Baixin. Developed with OpenAI Codex (GPT-6).
# SPDX-License-Identifier: Apache-2.0
"""Exact six-outcome example with no external data."""

import sys
from fractions import Fraction
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geometry import PAIR_OF, A, E, F, M, vertices


def example(values):
    total = sum(values)
    means = [[total-values[i]-values[a[i]] for i in range(6)] for a in A]
    for i in range(6):
        marginals = sorted(total-values[i]-values[j] for j in range(6) if i != j)
        assert sorted(p[i] for p in means) == sorted(3*marginals)
    scores = []
    losses = []
    for i, j in E:
        d = values[i]-values[j]
        assert d != 0
        sign = [(d*(p[i]-p[j]) > 0)-(d*(p[i]-p[j]) < 0) for p in means]
        scores.append(vertices([1+s for s in sign]))
        losses.append(vertices([abs(d)*(1-s) for s in sign]))
    baseline = sum(abs(values[i]-values[j]) for i, j in E)
    charged = {}
    for dual, mat, p in zip(PAIR_OF, M, means, strict=True):
        cross = [values[i]+values[j] for i, j in mat]
        delta = sum(abs(a-b) for a, b in combinations(cross, 2))
        billed = 0
        credit = 0
        for i, j in E:
            u = (p[i]-p[j])*(values[i]-values[j])
            vote = (u > 0)-(u < 0)
            billed += (1-vote)*abs(values[i]-values[j])
            credit += 1+vote
        assert billed == baseline+2*delta
        assert credit <= len(E)
        charged[dual] = credit
    # The 15 coefficients passed to the Lean rank_identity lemma.
    assert [charged[e] for e in E] == [3, 11, 11, 11, 7, 9, 9, 9, 13, 5, 5, 13, 15, 7, 7]
    assert [sum(charged[PAIR_OF[h]] for h in q) for q in F] == [43]*3+[47]*3
    for metric, matrix in (("order", scores), ("shortfall", losses)):
        totals = list(map(sum, zip(*matrix, strict=True)))
        divisor = 60*len(E)
        ans = [Fraction(j, divisor) for j in
               (sum(map(min, matrix)), min(totals), max(totals), sum(map(max, matrix)))]
        print(values, metric, "pair lower, common interval, pair upper", *ans)
        print("  five, ten-round vertices", *[Fraction(t, divisor) for t in totals])
        yield ans


if __name__ == "__main__":
    assert __debug__
    for y in (tuple(range(6)), (0, 1, 3, 7, 15, 31), (1, 2, 3, 6, 8, 9)):
        order, loss = list(example(y))
        assert order[1:3] == [Fraction(43, 150), Fraction(47, 150)]
        if y == tuple(range(6)):
            assert order == [Fraction(x, 150) for x in (31, 43, 47, 57)]
            assert loss == [Fraction(x, 150) for x in (241, 259, 271, 293)]
