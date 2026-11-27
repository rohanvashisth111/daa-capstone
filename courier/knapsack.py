"""0/1 knapsack with two capacity dimensions (weight and volume), dynamic programming.

dp[w][v] = best total value using at most w weight-units and v volume-units.
Time O(n * W * V); each item's decision table is stored to recover the chosen set.
Weights/volumes are rounded UP to grid units, so every DP-feasible set is truly feasible.
"""
from __future__ import annotations
import math


def knapsack_2d(items, cap_w: float, cap_v: float, grid: int = 100):
    """items: objects with .weight .volume .value. Returns (indices, total_value)."""
    if not items:
        return [], 0.0
    w_res, v_res = cap_w / grid, cap_v / grid
    W, V = grid, grid
    wu = [max(1, math.ceil(it.weight / w_res - 1e-9)) for it in items]
    vu = [max(1, math.ceil(it.volume / v_res - 1e-9)) for it in items]
    dp = [[0.0] * (V + 1) for _ in range(W + 1)]
    taken = []
    for i, it in enumerate(items):
        flags = bytearray((W + 1) * (V + 1))
        a, b, val = wu[i], vu[i], it.value
        if a <= W and b <= V:
            for w in range(W, a - 1, -1):
                row, prev = dp[w], dp[w - a]
                base = w * (V + 1)
                for v in range(V, b - 1, -1):
                    cand = prev[v - b] + val
                    if cand > row[v]:
                        row[v] = cand
                        flags[base + v] = 1
        taken.append(flags)
    chosen, w, v = [], W, V
    for i in range(len(items) - 1, -1, -1):
        if taken[i][w * (V + 1) + v]:
            chosen.append(i)
            w -= wu[i]
            v -= vu[i]
    chosen.reverse()
    return chosen, dp[W][V]


def greedy_by_density(items, cap_w: float, cap_v: float):
    """Baseline: take items by value / (weight fraction + volume fraction) while they fit."""
    order = sorted(range(len(items)), key=lambda i: -items[i].value /
                   (items[i].weight / cap_w + items[i].volume / cap_v))
    chosen, w, v, total = [], 0.0, 0.0, 0.0
    for i in order:
        it = items[i]
        if w + it.weight <= cap_w and v + it.volume <= cap_v:
            chosen.append(i)
            w += it.weight
            v += it.volume
            total += it.value
    return sorted(chosen), total


def fill_residual(items, chosen, cap_w: float, cap_v: float):
    """Add unchosen items (best density first) that fit in the TRUE residual capacity.
    Recovers the slack lost to the DP's conservative round-up."""
    chosen = list(chosen)
    w = sum(items[i].weight for i in chosen)
    v = sum(items[i].volume for i in chosen)
    rest = [i for i in range(len(items)) if i not in set(chosen)]
    rest.sort(key=lambda i: -items[i].value / (items[i].weight / cap_w + items[i].volume / cap_v))
    for i in rest:
        if w + items[i].weight <= cap_w + 1e-9 and v + items[i].volume <= cap_v + 1e-9:
            chosen.append(i)
            w += items[i].weight
            v += items[i].volume
    return sorted(chosen)


def select_parcels(items, cap_w: float, cap_v: float, grid: int = 100):
    """DP (+ residual fill), compared against the greedy baseline; best feasible set wins.

    Returns (indices, value, info) where info records both candidates' values.
    """
    dp_idx, dp_val_raw = knapsack_2d(items, cap_w, cap_v, grid)
    dp_idx = fill_residual(items, dp_idx, cap_w, cap_v)
    dp_val = sum(items[i].value for i in dp_idx)
    gr_idx, gr_val = greedy_by_density(items, cap_w, cap_v)
    gr_idx = fill_residual(items, gr_idx, cap_w, cap_v)
    gr_val = sum(items[i].value for i in gr_idx)
    info = {"dp_raw_value": dp_val_raw, "dp_value": dp_val, "greedy_value": gr_val}
    if dp_val >= gr_val:
        info["winner"] = "dp"
        return dp_idx, dp_val, info
    info["winner"] = "greedy"
    return gr_idx, gr_val, info
