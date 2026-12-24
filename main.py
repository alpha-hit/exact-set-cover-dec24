#!/usr/bin/env python3
"""Exact minimum set cover solver (iterative-deepening decision search).

Reads T cases from stdin. Each case: U M, then M subsets of {0..U-1}.
Prints, per case, the minimum number of subsets whose union is the whole
universe, or -1 when that is impossible.

Method
------
Instead of optimising directly, this solver answers the decision question
"can the universe be covered with k subsets?" for k = lower bound,
lower bound + 1, ... until the answer is yes.  The first feasible k is the
exact optimum; if no k below the greedy upper bound works, the upper bound
itself is optimal.

* Subsets are Python int bitmasks.  Duplicates and dominated subsets
  (contained in another subset) are removed first.
* Elements are relabelled rarest-first, so the lowest set bit of the
  uncovered mask is a minimum-degree element.  Subsets are ordered by a
  rarity score (covering rare elements is valuable), which is the order
  branches are tried in.
* Upper bound: greedy cover, improved by redundant-subset removal, a
  2-for-1 swap local search, and a few jittered greedy restarts.
* Decision search prunes with a packing lower bound (uncovered elements
  pairwise sharing no subset each need their own subset), a counting bound
  (remaining elements vs. budget times the largest subset), forced moves
  for degree-1 elements, and a memo of uncovered masks already proven
  uncoverable within a given budget.
"""

import random
import sys

sys.setrecursionlimit(10000)


def _prepare(universe_size, subsets):
    """Normalise an instance.

    Returns (full_mask, masks, elem_subsets, conflict, max_cover) with
    elements relabelled rarest-first, or None if the universe cannot be
    covered at all.
    """
    u = universe_size
    full = (1 << u) - 1
    masks = list({m & full for m in subsets if m & full})
    union = 0
    for m in masks:
        union |= m
    if union != full:
        return None

    # Drop dominated subsets (contained in a strictly larger subset).
    masks.sort(key=lambda m: -m.bit_count())
    kept = []
    kept_sizes = []
    for m in masks:
        size = m.bit_count()
        dominated = False
        for other, other_size in zip(kept, kept_sizes):
            if other_size <= size:
                break
            if m & ~other == 0:
                dominated = True
                break
        if not dominated:
            kept.append(m)
            kept_sizes.append(size)
    masks = kept

    # Element degrees and conflict masks in the original labelling, used
    # only to choose the relabelling (rarest, then least-conflicting).
    degree = [0] * u
    for m in masks:
        rest = m
        while rest:
            bit = rest & -rest
            degree[bit.bit_length() - 1] += 1
            rest ^= bit
    containing = [[] for _ in range(u)]
    for m in masks:
        rest = m
        while rest:
            bit = rest & -rest
            containing[bit.bit_length() - 1].append(m)
            rest ^= bit
    conflict_size = [0] * u
    for e in range(u):
        c = 0
        for m in containing[e]:
            c |= m
        conflict_size[e] = c.bit_count()
    order = sorted(range(u), key=lambda e: (degree[e], conflict_size[e]))
    inverse = [0] * u
    for new_index, old in enumerate(order):
        inverse[old] = new_index

    relabelled = []
    for m in masks:
        new_mask = 0
        rest = m
        while rest:
            bit = rest & -rest
            new_mask |= 1 << inverse[bit.bit_length() - 1]
            rest ^= bit
        relabelled.append(new_mask)
    masks = relabelled

    # Rarity score per subset: sum of 1/degree over its (new) elements.
    new_degree = [degree[old] for old in order]
    weight = [1.0 / d for d in new_degree]

    def rarity(m):
        total = 0.0
        rest = m
        while rest:
            bit = rest & -rest
            total += weight[bit.bit_length() - 1]
            rest ^= bit
        return total

    masks.sort(key=rarity, reverse=True)

    elem_subsets = [[] for _ in range(u)]
    for i, m in enumerate(masks):
        rest = m
        while rest:
            bit = rest & -rest
            elem_subsets[bit.bit_length() - 1].append(i)
            rest ^= bit
    conflict = [0] * u
    for e in range(u):
        c = 0
        for i in elem_subsets[e]:
            c |= masks[i]
        conflict[e] = c
    max_cover = max(m.bit_count() for m in masks)
    return full, masks, elem_subsets, conflict, max_cover


def _upper_bound(full, masks, lower=1):
    """Greedy cover improved by local search and jittered restarts."""
    def greedy(weights=None):
        uncovered = full
        chosen = []
        while uncovered:
            best_i = -1
            best_score = -1.0
            for i, m in enumerate(masks):
                cov = (m & uncovered).bit_count()
                score = cov if weights is None else cov * weights[i]
                if score > best_score:
                    best_score = score
                    best_i = i
            chosen.append(best_i)
            uncovered &= ~masks[best_i]
        return chosen

    def improve(chosen):
        chosen = list(chosen)
        # Remove redundant subsets.
        changed = True
        while changed:
            changed = False
            for pos in range(len(chosen)):
                rest_union = 0
                for j, idx in enumerate(chosen):
                    if j != pos:
                        rest_union |= masks[idx]
                if rest_union == full:
                    del chosen[pos]
                    changed = True
                    break
        # 2-for-1 swaps: replace a pair by a single subset covering
        # everything the pair privately covers.
        improved = True
        while improved and len(chosen) > 1:
            improved = False
            for a in range(len(chosen)):
                for b in range(a + 1, len(chosen)):
                    others = 0
                    for j, idx in enumerate(chosen):
                        if j != a and j != b:
                            others |= masks[idx]
                    private = full & ~others
                    for i, m in enumerate(masks):
                        if m & private == private:
                            chosen = [idx for j, idx in enumerate(chosen)
                                      if j != a and j != b]
                            chosen.append(i)
                            improved = True
                            break
                    if improved:
                        break
                if improved:
                    break
        return chosen

    best = improve(greedy())
    rng = random.Random(0x51AB3 ^ len(masks) ^ (full.bit_count() << 7)
                        ^ sum(masks))
    for _ in range(10):
        if len(best) <= lower:
            break
        weights = [1.0 + rng.random() * 0.8 for _ in masks]
        candidate = improve(greedy(weights))
        if len(candidate) < len(best):
            best = candidate
    return len(best)


def solve_case(universe_size, subsets):
    """Return the exact minimum cover size, or -1 if impossible."""
    u = universe_size
    if u == 0:
        return 0
    prepared = _prepare(u, subsets)
    if prepared is None:
        return -1
    full, masks, elem_subsets, conflict, max_cover = prepared

    # Root lower bound: packing + counting.
    rem = full
    lower = 0
    while rem:
        e = (rem & -rem).bit_length() - 1
        lower += 1
        rem &= ~conflict[e]
    counting = -(-u // max_cover)
    if counting > lower:
        lower = counting

    upper = _upper_bound(full, masks, lower)
    if upper <= lower:
        return upper

    ms = masks
    es = elem_subsets
    cf = conflict
    # uncovered mask -> largest budget with which it was proven uncoverable
    failed = {}

    def can_cover(uncovered, budget, uncovered_count,
                  ms=ms, es=es, cf=cf, max_cover=max_cover):
        # Forced moves: while the rarest uncovered element has degree 1,
        # its only subset must be taken.
        while uncovered:
            if budget <= 0:
                return False
            if uncovered_count > budget * max_cover:
                return False
            e = (uncovered & -uncovered).bit_length() - 1
            candidates = es[e]
            if len(candidates) != 1:
                break
            uncovered &= ~ms[candidates[0]]
            uncovered_count = uncovered.bit_count()
            budget -= 1
        if not uncovered:
            return True
        if budget <= 0 or uncovered_count > budget * max_cover:
            return False
        seen_budget = failed.get(uncovered)
        if seen_budget is not None and seen_budget >= budget:
            return False
        e = (uncovered & -uncovered).bit_length() - 1
        candidates = es[e]
        if budget == 1:
            for i in candidates:
                if ms[i] & uncovered == uncovered:
                    return True
            failed[uncovered] = budget
            return False
        # Packing lower bound with early exit.
        rem = uncovered
        packing = 0
        while rem:
            ee = (rem & -rem).bit_length() - 1
            packing += 1
            if packing > budget:
                failed[uncovered] = budget
                return False
            rem &= ~cf[ee]
        for i in candidates:
            new_uncovered = uncovered & ~ms[i]
            if can_cover(new_uncovered, budget - 1,
                         new_uncovered.bit_count()):
                return True
        if failed.get(uncovered, -1) < budget:
            failed[uncovered] = budget
        return False

    for k in range(lower, upper):
        if can_cover(full, k, u):
            return k
    return upper


def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    if not data:
        return
    pos = 1
    answers = []
    cache = {}
    for _ in range(data[0]):
        if pos + 1 >= len(data):
            break
        u = data[pos]
        m = data[pos + 1]
        pos += 2
        subsets = []
        for _ in range(m):
            if pos >= len(data):
                break
            k = data[pos]
            pos += 1
            mask = 0
            for _ in range(k):
                if pos >= len(data):
                    break
                element = data[pos]
                pos += 1
                if 0 <= element < u:
                    mask |= 1 << element
            subsets.append(mask)
        key = (u, tuple(sorted(subsets)))
        answer = cache.get(key)
        if answer is None:
            answer = solve_case(u, subsets)
            cache[key] = answer
        answers.append(str(answer))
    sys.stdout.write("\n".join(answers))
    if answers:
        sys.stdout.write("\n")


if __name__ == "__main__":
    main()
