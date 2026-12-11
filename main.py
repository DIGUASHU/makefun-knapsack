#!/usr/bin/env python3
"""Exact 0/1 knapsack solver for the make.fun "0/1 Knapsack Blitz" bounty.

Reads one batch of cases from /input/<id>.in and writes one answer per
case to /output/<id>.out (MAKEFUN_OUTPUT_DIR stands in for /output when
set, e.g. for local testing).

Input format: first line T, then per case a line "N W" followed by N lines
"weight value".  Every case meets at least one of four bounds, so the
solver picks, per case, the cheapest exact method among:

  (1) DP over capacities when n * W <= 2,000,000
  (2) DP over values    when n * total_value <= 2,000,000
  (3) meet in the middle when n <= 30
  (4) the sum of all values when every usable item fits (total weight <= W)

Items heavier than W can never be used and value-0 items never change the
answer, so both are dropped up front.  Standard library only.
"""

import os
from bisect import bisect_right
from collections import Counter

CAP_LIMIT = 2_000_000
VAL_LIMIT = 2_000_000


def dp_capacity(items, W):
    """Max value with capacity W.  dp[c] = best value using capacity <= c."""
    dp = [0] * (W + 1)
    for w, v in items:
        # new[c] = max(dp[c], dp[c - w] + v); zip pairs dp[w+j] with dp[j],
        # i.e. the old dp values, so each item is used at most once.
        dp[w:] = [a if a >= b + v else b + v for a, b in zip(dp[w:], dp)]
    return dp[W]


def dp_value(items, total_value, W):
    """Min weight to reach each value; answer is the largest value whose
    min weight fits.  dp[v] = least weight achieving value v."""
    INF = 1 << 62
    dp = [INF] * (total_value + 1)
    dp[0] = 0
    for w, v in items:
        dp[v:] = [a if a <= b + w else b + w for a, b in zip(dp[v:], dp)]
    for value in range(total_value, -1, -1):
        if dp[value] <= W:
            return value
    return 0


def meet_in_middle(items, W):
    """Exact meet in the middle for n <= 30."""
    n = len(items)
    half = n // 2
    left, right = items[:half], items[half:]

    def subsets(part):
        subs = [(0, 0)]
        for w, v in part:
            subs += [(sw + w, sv + v) for sw, sv in subs]
        subs.sort()
        # Keep only Pareto-optimal pairs: increasing weight, strictly
        # increasing value (a pair is useless if a lighter one is as good).
        pruned = []
        best_v = -1
        for sw, sv in subs:
            if sv > best_v:
                pruned.append((sw, sv))
                best_v = sv
        return pruned

    L = subsets(left)
    R = subsets(right)
    r_weights = [sw for sw, _ in R]
    r_values = [sv for _, sv in R]
    best = 0
    for sw, sv in L:
        if sw > W:
            break
        room = W - sw
        j = bisect_right(r_weights, room) - 1
        if j >= 0 and sv + r_values[j] > best:
            best = sv + r_values[j]
    return best


def pareto_frontier(items, W):
    """Exact fallback: keep the list of (weight, value) pairs no other pair
    beats, item by item.  Used only if no bound's method applies."""
    frontier = [(0, 0)]
    for w, v in items:
        cand = [(sw + w, sv + v) for sw, sv in frontier if sw + w <= W]
        merged = sorted(frontier + cand)
        new = []
        best_v = -1
        for sw, sv in merged:
            if sv > best_v:
                new.append((sw, sv))
                best_v = sv
        frontier = new
    return frontier[-1][1] if frontier else 0


def solve_case(items, W):
    """items: list of (weight, value) with weight >= 1, value >= 0."""
    usable = [(w, v) for w, v in items if w <= W and v > 0]
    if not usable or W == 0:
        return 0
    # Bundle equal items by binary splitting: c copies of (w, v) become
    # 0/1 items (w, v), (2w, 2v), (4w, 4v), ... -- exact, and it shrinks
    # batches full of duplicates (e.g. 20,000 equal items) to a handful.
    expanded = []
    for (w, v), c in Counter(usable).items():
        k = 1
        while c > 0:
            take = k if k < c else c
            expanded.append((w * take, v * take))
            c -= take
            k *= 2
    usable = expanded
    n = len(usable)
    total_w = 0
    total_v = 0
    for w, v in usable:
        total_w += w
        total_v += v
    if total_w <= W:
        return total_v  # bound (4): everything fits

    cap_cost = n * W if n * W <= CAP_LIMIT else None
    val_cost = n * total_v if n * total_v <= VAL_LIMIT else None
    mitm_cost = (1 << (n // 2)) * n if n <= 30 else None

    costs = [(c, m) for c, m in
             ((cap_cost, 0), (val_cost, 1), (mitm_cost, 2)) if c is not None]
    if costs:
        _, method = min(costs)
        if method == 0:
            return dp_capacity(usable, W)
        if method == 1:
            return dp_value(usable, total_v, W)
        return meet_in_middle(usable, W)
    return pareto_frontier(usable, W)


def main():
    if os.path.isdir("/input"):
        in_dir = "/input"
    else:
        in_dir = os.environ.get("KNAPSACK_INPUT_DIR", "input")
    in_files = sorted(f for f in os.listdir(in_dir) if f.endswith(".in"))
    in_path = os.path.join(in_dir, in_files[0])
    stem = in_files[0][:-3]

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, stem + ".out")

    with open(in_path, "rb") as fh:
        nums = list(map(int, fh.read().split()))
    pos = 0
    t = nums[pos]
    pos += 1
    answers = []
    for _ in range(t):
        n = nums[pos]
        W = nums[pos + 1]
        pos += 2
        items = []
        for _ in range(n):
            items.append((nums[pos], nums[pos + 1]))
            pos += 2
        answers.append(str(solve_case(items, W)))

    data = ("\n".join(answers) + "\n").encode("utf-8")
    with open(out_path, "wb") as fh:
        fh.write(data)


if __name__ == "__main__":
    main()
