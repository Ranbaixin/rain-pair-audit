# Copyright 2026 Ran Baixin. Developed with OpenAI Codex (GPT-6).
# SPDX-License-Identifier: Apache-2.0
"""Perfect matchings, exact balanced designs and their score bounds."""

from collections import Counter
from itertools import combinations
from math import gcd

E = tuple(combinations(range(6), 2))
M = tuple(x for x in combinations(E, 3) if len(set(sum(x, ()))) == 6)
F = tuple(
    q for q in combinations(range(15), 5)
    if len({ij for h in q for ij in M[h]}) == 15
)
A = tuple(tuple(next(v if u == i else u for u, v in mat if i in (u, v))
                for i in range(6)) for mat in M)
PAIR_OF = tuple(tuple(r for r, q in enumerate(F) if h in q) for h in range(15))

SEEDS = {
    33: (((0, 1, 2, 3, 4, 12), 15), ((0, 3, 6, 9, 12, 15), 1)),
    32: (((0, 1, 2, 3, 4, 8), 26), ((0, 1, 2, 16, 17, 18), 4),
         ((0, 4, 8, 16, 20, 24), 1)),
}


def geometry():
    assert len(M) == 15 and len(F) == 6 and set(PAIR_OF) == set(E)
    dual = {tuple(sorted(PAIR_OF[h] for h, m in enumerate(M) if e in m)) for e in E}
    assert dual == set(M)
    for q in F:
        for selected in (q, sorted(set(range(15)) - set(q))):
            pairs = Counter(e for h in selected for e in M[h])
            assert set(pairs) == set(E) and set(pairs.values()) == {len(selected) // 5}
    assert all(a[i] != i and a[a[i]] == i for a in A for i in range(6))
    print("15 matchings, six resolutions and their six complements checked.")


def blocks(n):
    freq = Counter()
    for seed, weight in SEEDS[n]:
        for a in range(1, n):
            if gcd(a, n) == 1:
                for b in range(n):
                    freq[tuple(sorted((a*j + b) % n for j in seed))] += weight
    pairs = Counter()
    for block, count in freq.items():
        for i, j in E:
            pairs[block[i], block[j]] += count
    assert len(pairs) == n*(n-1)//2 and len(set(pairs.values())) == 1
    lam = pairs[0, 1]
    assert 15*freq.total() == len(pairs)*lam
    assert (n-1)*lam % 5 == 0
    print("Roster, unique blocks, weighted blocks, pair count",
          n, len(freq), freq.total(), lam)
    return dict(sorted(freq.items())), lam


def vertices(x):
    """Return the 12 possible extreme expected values times 30."""
    total = sum(x)
    first = [sum(x[h] for h in q) for q in F]
    assert sum(first) == 2*total
    return [6*t for t in first] + [3*(total-t) for t in first]


def independent_vertices():
    """Enumerate all basic feasible solutions without using the resolution argument."""
    # Five independent redundancies among the 15 edge equations. All right
    # sides are 1, so the variables here equal 5 times the probabilities.
    rows = [[int(e in mat) for mat in M] + [1] for e in E]

    def reduce_system(columns):
        matrix = [[row[i] for i in columns] + [1] for row in rows]
        r = 0
        for k in range(len(columns)):
            j = next((i for i in range(r, len(matrix)) if matrix[i][k]), None)
            if j is None:
                continue
            matrix[r], matrix[j] = matrix[j], matrix[r]
            p = matrix[r]
            for i, q in enumerate(matrix):
                if i != r and q[k]:
                    c, d = p[k], q[k]
                    matrix[i] = [c*x-d*y for x, y in zip(q, p, strict=True)]
            r += 1
        return r, matrix

    rank, _ = reduce_system(range(15))
    assert rank == 10
    found = set()
    trials = 0
    for basis in combinations(range(15), rank):
        trials += 1
        count, arr = reduce_system(basis)
        if count < rank:
            continue
        assert not any(any(row) for row in arr[rank:])
        if any(row[i]*row[-1] < 0 for i, row in enumerate(arr[:rank])):
            continue
        x = [0]*15
        for i, j in enumerate(basis):
            a, rem = divmod(2*arr[i][-1], arr[i][i])
            assert rem == 0
            x[j] = a
        assert sum(x) == 10
        assert all(sum(a*b for a, b in zip(r[:15], x, strict=True)) == 2 for r in rows)
        found.add(tuple(x))
    claimed = {tuple(2*int(h in q) for h in range(15)) for q in F}
    claimed |= {tuple(int(h not in q) for h in range(15)) for q in F}
    assert found == claimed and len(claimed) == 12
    print("Edge-equation rank, bases checked, vertices", rank, trials, len(found))


if __name__ == "__main__":
    assert __debug__
    geometry()
    for n in SEEDS:
        blocks(n)
    independent_vertices()
