"""Route optimisation over the metric closure D (index 0 = depot).

exact:        Held-Karp dynamic programming, O(m^2 2^m)
approx:       MST preorder walk (2-approximation under the triangle inequality)
heuristics:   nearest neighbour, 2-opt local search
deadline:     hill climbing on distance + lateness penalty
"""
from __future__ import annotations
import itertools
import time
from .graph import prim_mst, INF


def tour_length(tour: list[int], D) -> float:
    if len(tour) < 2:
        return 0.0
    return sum(D[tour[i]][tour[(i + 1) % len(tour)]] for i in range(len(tour)))


def held_karp(D):
    """Exact TSP by bitmask DP. Practical for up to ~14 stops in pure Python."""
    n = len(D)
    m = n - 1
    if m <= 0:
        return 0.0, [0]
    full = 1 << m
    dp = [[INF] * m for _ in range(full)]
    par = [[-1] * m for _ in range(full)]
    for j in range(m):
        dp[1 << j][j] = D[0][j + 1]
    for mask in range(1, full):
        row = dp[mask]
        for j in range(m):
            cur = row[j]
            if cur == INF or not (mask >> j) & 1:
                continue
            for k in range(m):
                if (mask >> k) & 1:
                    continue
                nm = mask | (1 << k)
                c = cur + D[j + 1][k + 1]
                if c < dp[nm][k]:
                    dp[nm][k] = c
                    par[nm][k] = j
    last = min(range(m), key=lambda j: dp[full - 1][j] + D[j + 1][0])
    cost = dp[full - 1][last] + D[last + 1][0]
    tour, mask, j = [], full - 1, last
    while j != -1:
        tour.append(j + 1)
        pj = par[mask][j]
        mask ^= 1 << j
        j = pj
    tour.append(0)
    tour.reverse()
    return cost, tour


def nearest_neighbor(D, start: int = 0) -> list[int]:
    n = len(D)
    tour, left = [start], set(range(n)) - {start}
    while left:
        nxt = min(left, key=lambda j: D[tour[-1]][j])
        tour.append(nxt)
        left.remove(nxt)
    return tour


def mst_two_approx(D) -> list[int]:
    """Preorder walk of the MST. Length <= 2 * MST <= 2 * OPT (metric TSP)."""
    n = len(D)
    edges, _ = prim_mst(D)
    children: dict[int, list[int]] = {i: [] for i in range(n)}
    for u, v, _w in edges:
        children[u].append(v)
    for u in children:
        children[u].sort(key=lambda v: D[u][v])
    tour, stack = [], [0]
    while stack:
        u = stack.pop()
        tour.append(u)
        stack.extend(reversed(children[u]))
    return tour


def two_opt(tour: list[int], D, max_passes: int = 100) -> list[int]:
    t = list(tour)
    n = len(t)
    if n < 4:
        return t
    for _ in range(max_passes):
        improved = False
        for i in range(1, n - 1):
            for j in range(i + 1, n):
                a, b = t[i - 1], t[i]
                c, d = t[j], t[(j + 1) % n]
                if D[a][c] + D[b][d] < D[a][b] + D[c][d] - 1e-9:
                    t[i:j + 1] = reversed(t[i:j + 1])
                    improved = True
        if not improved:
            break
    return t


def simulate(tour, D, deadlines, speed_kmh, service_min):
    """Return (distance_km, {stop: arrival_min}, total_lateness_min)."""
    t = dist = late = 0.0
    arrivals, prev = {}, 0
    for s in tour[1:]:
        d = D[prev][s]
        dist += d
        t += d / speed_kmh * 60
        arrivals[s] = t
        dl = deadlines.get(s)
        if dl is not None and t > dl:
            late += t - dl
        t += service_min
        prev = s
    dist += D[prev][0]
    return dist, arrivals, late


def deadline_refine(tour, D, deadlines, speed_kmh, service_min,
                    penalty: float = 1.0, max_passes: int = 30) -> list[int]:
    """Hill climbing (2-opt reversal + relocate) on distance + penalty*lateness."""
    def cost(tr):
        dist, _, late = simulate(tr, D, deadlines, speed_kmh, service_min)
        return dist + penalty * late

    best, best_c = list(tour), cost(tour)
    n = len(best)
    for _ in range(max_passes):
        improved = False
        for i in range(1, n - 1):
            for j in range(i + 1, n):
                cand = best[:i] + best[i:j + 1][::-1] + best[j + 1:]
                c = cost(cand)
                if c < best_c - 1e-9:
                    best, best_c, improved = cand, c, True
        for i in range(1, n):
            for k in range(1, n):
                if i == k:
                    continue
                cand = best[:i] + best[i + 1:]
                cand.insert(k, best[i])
                c = cost(cand)
                if c < best_c - 1e-9:
                    best, best_c, improved = cand, c, True
        if not improved:
            break
    return best


def solve_route(D, exact_limit: int = 12):
    """Run every method; return ({name: (length, tour, seconds)}, MST lower bound)."""
    results = {}

    def run(name, fn):
        t0 = time.perf_counter()
        tour = fn()
        results[name] = (tour_length(tour, D), tour, time.perf_counter() - t0)

    run("nearest_neighbor", lambda: nearest_neighbor(D))
    run("mst_2approx", lambda: mst_two_approx(D))
    run("nn_2opt", lambda: two_opt(results["nearest_neighbor"][1], D))
    run("mst_2opt", lambda: two_opt(results["mst_2approx"][1], D))
    if len(D) - 1 <= exact_limit:
        t0 = time.perf_counter()
        cost, tour = held_karp(D)
        results["held_karp"] = (cost, tour, time.perf_counter() - t0)
    _, lb = prim_mst(D)
    return results, lb


def brute_force(D):
    """Reference solver for tests (m <= 8)."""
    m = len(D) - 1
    best = (INF, None)
    for perm in itertools.permutations(range(1, m + 1)):
        tr = [0, *perm]
        c = tour_length(tr, D)
        if c < best[0]:
            best = (c, tr)
    return best
