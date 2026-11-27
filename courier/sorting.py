"""Sorting algorithms implemented from scratch (stable merge sort, counting sort)."""
from __future__ import annotations
from typing import Callable, Iterable, Sequence, TypeVar

T = TypeVar("T")


def merge_sort(items: Iterable[T], key: Callable[[T], object] | None = None,
               reverse: bool = False) -> list[T]:
    """Stable top-down merge sort. O(n log n) time, O(n) extra space."""
    key = key or (lambda x: x)
    arr = list(items)
    if len(arr) <= 1:
        return arr
    keyed = [(key(x), x) for x in arr]  # compute each key once

    def take_right(kl, kr) -> bool:
        # strict comparison keeps equal elements in original order (stability)
        return kr > kl if reverse else kr < kl

    def sort(a: list) -> list:
        if len(a) <= 1:
            return a
        mid = len(a) // 2
        left, right = sort(a[:mid]), sort(a[mid:])
        out, i, j = [], 0, 0
        while i < len(left) and j < len(right):
            if take_right(left[i][0], right[j][0]):
                out.append(right[j]); j += 1
            else:
                out.append(left[i]); i += 1
        out.extend(left[i:]); out.extend(right[j:])
        return out

    return [x for _, x in sort(keyed)]


def counting_sort(items: Sequence[T], key: Callable[[T], int], lo: int, hi: int,
                  reverse: bool = False) -> list[T]:
    """Stable counting sort for small integer keys (e.g. priority 1..3). O(n + k)."""
    buckets: list[list[T]] = [[] for _ in range(hi - lo + 1)]
    for x in items:
        buckets[key(x) - lo].append(x)
    if reverse:
        buckets.reverse()
    return [x for b in buckets for x in b]


def sort_parcels(parcels: Iterable) -> list:
    """Dispatch order: express first, then earliest deadline, then heaviest."""
    return merge_sort(parcels, key=lambda p: (-p.priority, p.deadline, -p.weight, p.id))
