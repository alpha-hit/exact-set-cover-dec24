# Exact Set Cover Benchmark — iterative-deepening solver

A fast exact solver for minimum set cover, built for a
[make.fun](https://make.fun/?ref=je8435hb) bounty. Python 3 standard
library only, no network.

## Problem

Input: `T` cases. Each case gives `U M` (1 ≤ U ≤ 40, 1 ≤ M ≤ 64) followed
by `M` subsets, each as `k e1 ... ek` with elements in `[0, U-1]`.
Output: per case, the minimum number of subsets whose union is the whole
universe `{0..U-1}`, or `-1` if impossible — one integer per line.

```
$ printf '2\n5 4\n3 0 1 2\n2 2 3\n2 3 4\n3 0 2 4\n4 3\n2 0 1\n2 1 2\n1 0\n' | python3 main.py
2
-1
```

## Algorithm

Iterative-deepening decision search: instead of optimising directly, it
answers "can the universe be covered with k subsets?" for
k = lower bound, lower bound + 1, … The first feasible k is the exact
optimum; if no k below the greedy upper bound works, the upper bound is
optimal.

- Subsets are int bitmasks; duplicates and dominated subsets (contained in
  another subset) are removed.
- Elements are relabelled rarest-first (ties broken by conflict size), so
  the lowest set bit of the uncovered mask is a minimum-degree element.
  Subsets are ordered by a rarity score (sum of 1/degree over their
  elements); branches are tried in that order.
- Upper bound: greedy cover improved by redundant-subset removal, a
  2-for-1 swap local search, and jittered greedy restarts.
- Decision search prunes with a packing lower bound (uncovered elements
  pairwise sharing no subset each need their own subset), a counting
  bound (remaining elements vs. budget × largest subset), forced moves
  for degree-1 elements, a direct scan when the budget is 1, and a memo
  of uncovered masks already proven uncoverable within a given budget.

Identical cases in one input are answered from a cache.

## Verification

- Sample above passes.
- Compared against brute-force enumeration on 3,000 random small
  instances (U ≤ 16, mixed styles incl. empty/duplicate/dominated subsets
  and impossible cases): 0 mismatches. `test_main.py` re-checks 400 of
  these plus edge cases (`python3 -m unittest`).

## Benchmarks

Measured on the build machine, 20 random instances per row, U = 40, M = 64
(`k` = fixed subset size, `p` = element inclusion probability):

| regime | median / case | worst / case |
|--------|---------------|--------------|
| k=4    | 14 ms         | 43 ms        |
| k=6    | 8.8 ms        | 31 ms        |
| k=7    | 12 ms         | 46 ms        |
| k=8    | 14 ms         | 23 ms        |
| k=12   | 4.6 ms        | 5.5 ms       |
| p=0.15 | 6.8 ms        | 30 ms        |
| p=0.2  | 7.0 ms        | 13 ms        |
| p=0.3  | 2.8 ms        | 8.8 ms       |

Whole-process batches including Python start-up: 20 hard k=7 cases in
~0.39 s; 64 mixed cases (U up to 40, M = 64) in ~0.56 s.

## License

MIT — see `LICENSE`.
