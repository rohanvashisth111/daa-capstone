"""Bin packing approximation algorithms (vehicles are bins, parcels are items).

Two-dimensional (weight, volume) items are reduced to one 'size' = max of the two
capacity fractions, a standard vector-packing heuristic. First Fit Decreasing
uses at most 11/9 OPT + 6/9 bins in the 1-D case.
"""
from __future__ import annotations
import math
from .sorting import merge_sort


def size_of(item, cap_w: float, cap_v: float) -> float:
    return max(item.weight / cap_w, item.volume / cap_v)


def lower_bound(items, cap_w: float, cap_v: float) -> int:
    if not items:
        return 0
    fw = sum(i.weight for i in items) / cap_w
    fv = sum(i.volume for i in items) / cap_v
    return math.ceil(max(fw, fv) - 1e-9)


def _fit(bins, caps, item) -> int:
    for b, (w, v) in enumerate(bins):
        cw, cv = caps[b]
        if w + item.weight <= cw + 1e-9 and v + item.volume <= cv + 1e-9:
            return b
    return -1


def first_fit(items, capacities):
    """First Fit in the given order. capacities: list of (max_w, max_v), opened in order."""
    return _pack(list(items), capacities)


def first_fit_decreasing(items, capacities):
    """First Fit after sorting by size, largest first (merge sort)."""
    cw, cv = capacities[0]
    ordered = merge_sort(items, key=lambda i: size_of(i, cw, cv), reverse=True)
    return _pack(ordered, capacities)


def _pack(ordered, capacities):
    loads: list[tuple[float, float]] = []
    members: list[list] = []
    unplaced = []
    for it in ordered:
        b = _fit(loads, capacities, it)
        if b < 0:
            nb = len(loads)
            if nb < len(capacities) and it.weight <= capacities[nb][0] and it.volume <= capacities[nb][1]:
                loads.append((it.weight, it.volume))
                members.append([it])
            else:
                unplaced.append(it)
        else:
            loads[b] = (loads[b][0] + it.weight, loads[b][1] + it.volume)
            members[b].append(it)
    return members, unplaced
