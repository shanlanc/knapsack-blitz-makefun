"""Exact 0/1 knapsack solver.

Contract (make.fun "0/1 Knapsack Blitz"): the program runs once per test
case batch. It finds the single ``*.in`` file in ``/input``, reads the batch
(T cases; per case ``N W`` then N lines ``weight value``) and writes one
answer per line to ``/output/<same-id>.out``. For local testing it also
accepts ``argv[1]`` as the input path and ``argv[2]`` as the output path.

Pure Python 3.13 standard library, no network, no third-party packages.

Method, chosen per case by cheapest estimated cost (all exact):

* pre-filter: drop items with weight > W (never usable) and value 0 (never
  help); if nothing is left, or W == 0, the answer is 0; if every usable
  item fits, the answer is the sum of their values.
* capacity DP when n*W <= 2,000,000 (two inner-loop shapes, picked by W:
  a plain reversed loop at small W, one list comprehension per item
  above W = 384).
* value DP (min weight for each total value) when n*total_value <= 2M.
* meet in the middle when n <= 30: Pareto frontiers of both halves' subset
  sums are built incrementally (dominated pairs are dropped as they appear,
  so the frontier stays tiny on ordinary data) and combined with a
  two-pointer scan.
* Pareto-frontier DP as a fallback if no bound above applies (the rules say
  this cannot happen; it is kept exact and safe).
"""

import os
import sys
from itertools import islice

CAP_CELLS = 2000000          # n*W bound for the capacity DP
VAL_CELLS = 2000000          # n*total_value bound for the value DP
CAP_LC_MIN_W = 384           # use the list-comprehension DP above this W


# ---------------------------------------------------------------- capacity DP

def _cap_f(items, W):
    """Classic 0/1 DP over capacity, reversed Python loop."""
    dp = [0] * (W + 1)
    for wt, val in items:
        d = dp
        for c in range(W, wt - 1, -1):
            nv = d[c - wt] + val
            if nv > d[c]:
                d[c] = nv
    return dp[W]


def _cap_lc(items, W):
    """Same DP, but each item's pass is one list comprehension over a
    slice: ``dp[wt:]`` (a copy of the tail) is zipped with ``dp`` itself,
    so every pair is (dp[c], dp[c-wt]) read from the pre-update table,
    and the new values are built at C speed before the slice assignment
    writes them back. The 0/1 semantics hold because the whole right-hand
    side is evaluated before any assignment. Measured on the dev machine
    it beats both loop shapes once W is a few hundred (about 15-30%
    faster at W >= 400, e.g. 59 ms vs 73 ms at n=150, W=8000 and 62 ms
    vs 87 ms at n=1000, W=2000), but its per-item setup (two temporary
    lists of ~W) loses to the plain loop at small W, so _cap_f keeps
    W <= CAP_LC_MIN_W."""
    dp = [0] * (W + 1)
    for wt, val in items:
        dp[wt:] = [a if a >= b + val else b + val
                   for a, b in zip(dp[wt:], dp)]
    return dp[W]


# -------------------------------------------------------------------- value DP

def _val_dp(items, V, W):
    """DP over total value: dp[v] = least weight achieving value v exactly.
    Same reversed-iterator shape as the old _cap_h, with min instead of max."""
    INF = 1 << 100  # far above any achievable total weight (<= 2e16)
    dp = [INF] * (V + 1)
    dp[0] = 0
    for wt, val in items:
        for c, a, b in zip(range(V, val - 1, -1),
                           reversed(dp),
                           islice(reversed(dp), val, None)):
            nw = b + wt
            if nw < a:
                dp[c] = nw
    for v in range(V, -1, -1):
        if dp[v] <= W:
            return v
    return 0


# ------------------------------------------------------- meet in the middle

def _frontier(half, W):
    """Pareto frontier of a set of items' subset sums, as (weight, -value)
    pairs sorted by weight with values strictly increasing. Dominated pairs
    (another pair with <= weight and >= value) are dropped as they appear:
    dropping one can never lose the optimum, because the dominating pair
    stays usable in exactly the same ways. Pairs heavier than W are dropped
    too: they can never join a feasible solution."""
    fr = [(0, 0)]
    for w, v in half:
        new = [(sw + w, nv - v) for sw, nv in fr if sw + w <= W]
        merged = sorted(fr + new)
        pr = []
        best = 1  # -value is <= 0, so (0, 0) with -value 0 always survives
        for sw, nv in merged:
            if nv < best:
                pr.append((sw, nv))
                best = nv
        fr = pr
    return fr


def _mitm(items, W):
    """Meet in the middle over the two halves' Pareto frontiers."""
    h = len(items) // 2
    A = _frontier(items[:h], W)
    B = _frontier(items[h:], W)
    ws = [w for w, _ in A]
    pref = [-nv for _, nv in A]  # values, strictly increasing with weight
    na = len(ws)
    best = 0
    j = -1
    # B is sorted by weight ascending; walking it backwards makes the
    # remaining capacity grow monotonically, so the pointer into A only
    # ever moves forward (no binary search per query).
    for w, nv in reversed(B):
        rem = W - w
        while j + 1 < na and ws[j + 1] <= rem:
            j += 1
        if j >= 0:
            t = -nv + pref[j]
            if t > best:
                best = t
    return best


# ------------------------------------------------------------------ fallback

def _pareto(items, W):
    """Pareto-frontier DP over all items (exact; only used if no bound
    above applies). The last frontier entry has the largest weight <= W
    and, values being strictly increasing, the largest value."""
    return -_frontier(items, W)[-1][1]


# ------------------------------------------------------------------ per case

def _solve_case(items, W, tot_w, tot_v):
    n = len(items)
    if n == 0 or W == 0:
        return 0
    if tot_w <= W:
        return tot_v
    if n == 1:
        return items[0][1]
    # Estimated times in nanoseconds, calibrated on the dev machine:
    # capacity DP ~45 ns/cell, value DP ~100 ns/cell, meet in the middle
    # ~150 ns per enumerated subset. Only bounds the case actually meets
    # are considered; the cheapest wins.
    t_cap = n * W * 45 if n * W <= CAP_CELLS else -1
    t_val = n * tot_v * 100 if n * tot_v <= VAL_CELLS else -1
    if n <= 30:
        t_mitm = ((1 << (n // 2)) + (1 << (n - n // 2))) * 150
    else:
        t_mitm = -1
    if t_cap < 0 and t_val < 0 and t_mitm < 0:
        return _pareto(items, W)
    if 0 <= t_cap and (t_val < 0 or t_cap <= t_val) \
            and (t_mitm < 0 or t_cap <= t_mitm):
        return _cap_lc(items, W) if W > CAP_LC_MIN_W else _cap_f(items, W)
    if 0 <= t_val and (t_mitm < 0 or t_val <= t_mitm):
        return _val_dp(items, tot_v, W)
    return _mitm(items, W)


# ---------------------------------------------------------------------- main

def main():
    if len(sys.argv) >= 3:
        in_path, out_path = sys.argv[1], sys.argv[2]
    else:
        names = os.listdir('/input')
        in_name = None
        for nm in names:
            if nm.endswith('.in'):
                in_name = nm
                break
        if in_name is None:
            in_name = names[0]
        in_path = '/input/' + in_name
        stem = in_name[:-3] if in_name.endswith('.in') \
            else os.path.splitext(in_name)[0]
        out_path = '/output/' + stem + '.out'
        os.makedirs('/output', exist_ok=True)

    with open(in_path, 'rb') as f:
        data = f.read().split()
    if not data:
        with open(out_path, 'wb') as f:
            f.write(b'')
        return
    nums = list(map(int, data))

    t = nums[0]
    idx = 1
    out = []
    ap = out.append
    for _ in range(t):
        n = nums[idx]
        W = nums[idx + 1]
        idx += 2
        items = []
        tot_w = 0
        tot_v = 0
        iap = items.append
        end = idx + 2 * n
        for i in range(idx, end, 2):
            w = nums[i]
            v = nums[i + 1]
            if w <= W and v:
                iap((w, v))
                tot_w += w
                tot_v += v
        idx = end
        ap(_solve_case(items, W, tot_w, tot_v))

    with open(out_path, 'wb') as f:
        f.write(('\n'.join(map(str, out)) + '\n').encode() if out else b'')


if __name__ == '__main__':
    main()
