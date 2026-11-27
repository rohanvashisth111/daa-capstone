"""End-to-end planner: sort -> knapsack -> FFD fleet sizing -> sweep assignment
-> Dijkstra distance matrix -> TSP (exact/approx + deadline refinement) -> LIFO load plan."""
from __future__ import annotations
import math
import time
from dataclasses import dataclass, field
from .graph import distance_matrix, reconstruct_path
from .sorting import merge_sort, sort_parcels
from .knapsack import select_parcels
from .binpacking import first_fit_decreasing, lower_bound
from .tsp import solve_route, deadline_refine, simulate, tour_length
from .models import Problem, Parcel, Vehicle


@dataclass
class PlannerConfig:
    exact_limit: int = 12          # use Held-Karp when a route has <= this many stops
    deadline_refine: bool = True
    late_penalty: float = 1.0      # km-equivalent cost per late minute
    knapsack_grid: int = 100
    balance: float = 1.1           # soft load target multiplier for the sweep


@dataclass
class VehiclePlan:
    vehicle: Vehicle
    parcels: list[Parcel]
    stops: list[int]                       # destination node ids in visiting order
    road_path: list[int]                   # full node path depot -> ... -> depot
    distance_km: float
    baseline_km: float                     # same stops in dispatch (priority-sorted) order
    time_min: float
    arrivals: dict[int, float]
    late_parcels: list[str]
    load_weight: float
    load_volume: float
    load_sequence: list[tuple[str, int, float]]  # (parcel id, stop node, volume), loaded first -> last
    method: str


@dataclass
class Plan:
    vehicle_plans: list[VehiclePlan]
    deferred: list[Parcel]
    rejected: list[Parcel]
    stats: dict = field(default_factory=dict)

    def summary(self, problem: Problem) -> str:
        s, names = self.stats, problem.network.names
        out = ["=" * 66, " COURIER PLAN", "=" * 66,
               f" Parcels: {s['n_parcels']} total | {s['n_delivered']} planned | "
               f"{len(self.deferred)} deferred | {len(self.rejected)} rejected",
               f" Fleet sizing: FFD needs {s['ffd_bins']} vehicle(s) (lower bound {s['lower_bound']}); "
               f"{s['vehicles_used']} dispatched",
               f" Knapsack selection: {'DP used' if s['knapsack_used'] else 'not needed (all fit)'}"
               + (f", value {s['knapsack_value']:.0f} vs greedy {s['greedy_value']:.0f}" if s['knapsack_used'] else ""),
               f" Total distance: {s['total_km']:.1f} km (dispatch-order baseline {s['baseline_km']:.1f} km, "
               f"saving {s['saving_pct']:.1f}%)",
               f" On-time parcels: {s['on_time']}/{s['n_delivered']} | planning time {s['plan_seconds']:.2f}s", ""]
        for vp in self.vehicle_plans:
            out.append(f"-- {vp.vehicle.id}  [{vp.method}]  {len(vp.parcels)} parcels, {len(vp.stops)} stops")
            out.append(f"   load {vp.load_weight:.1f}/{vp.vehicle.max_weight:.0f} kg "
                       f"({100*vp.load_weight/vp.vehicle.max_weight:.0f}%), "
                       f"{vp.load_volume:.0f}/{vp.vehicle.max_volume:.0f} L "
                       f"({100*vp.load_volume/vp.vehicle.max_volume:.0f}%)")
            out.append(f"   route {vp.distance_km:.1f} km (baseline {vp.baseline_km:.1f}), "
                       f"{vp.time_min:.0f} min, late parcels: {len(vp.late_parcels)}")
            route = " -> ".join(["DEPOT"] + [names[x] for x in vp.stops] + ["DEPOT"])
            out.append(f"   {route}")
            order = ", ".join(f"{pid}@{names[st]}" for pid, st, _ in vp.load_sequence)
            out.append(f"   load order (first in = deepest): {order}")
            out.append("")
        if self.deferred:
            out.append("Deferred (next trip): " + ", ".join(p.id for p in self.deferred))
        if self.rejected:
            out.append("Rejected (too large for any vehicle): " + ", ".join(p.id for p in self.rejected))
        return "\n".join(out)


def _angle(problem: Problem, node: int) -> float:
    (dx, dy), (x, y) = problem.network.coords[problem.depot], problem.network.coords[node]
    return math.atan2(y - dy, x - dx)


def _sweep_assign(parcels, vehicles, k, problem, cfg):
    """Sweep clustering by polar angle around the depot, with a soft load target
    for balance and hard capacity limits; overflow goes first-fit to any vehicle."""
    ordered = merge_sort(parcels, key=lambda p: (_angle(problem, p.dest), p.dest, -p.priority))
    cap_w = sum(v.max_weight for v in vehicles[:k])
    cap_v = sum(v.max_volume for v in vehicles[:k])
    target = max(sum(p.weight for p in ordered) / cap_w, sum(p.volume for p in ordered) / cap_v) * cfg.balance
    loads = [[0.0, 0.0] for _ in vehicles]
    groups: list[list[Parcel]] = [[] for _ in vehicles]
    dropped, cur = [], 0

    def fits(i, p):
        v = vehicles[i]
        return loads[i][0] + p.weight <= v.max_weight and loads[i][1] + p.volume <= v.max_volume

    for p in ordered:
        placed = False
        while True:
            v = vehicles[cur]
            frac = max((loads[cur][0] + p.weight) / v.max_weight, (loads[cur][1] + p.volume) / v.max_volume)
            if fits(cur, p) and (frac <= target or cur == k - 1 or not groups[cur]):
                groups[cur].append(p); loads[cur][0] += p.weight; loads[cur][1] += p.volume
                placed = True
                break
            if cur < k - 1:
                cur += 1
            else:
                break
        if not placed:
            for i in range(len(vehicles)):  # overflow: first fit across the whole fleet
                if fits(i, p):
                    groups[i].append(p); loads[i][0] += p.weight; loads[i][1] += p.volume
                    placed = True
                    break
        if not placed:
            dropped.append(p)
    return groups, dropped


def _plan_vehicle(problem: Problem, vehicle: Vehicle, parcels: list[Parcel], cfg: PlannerConfig) -> VehiclePlan:
    stops_set = sorted({p.dest for p in parcels})
    nodes = [problem.depot] + stops_set
    D, prevs = distance_matrix(problem.network, nodes)
    results, _lb = solve_route(D, cfg.exact_limit)
    method, (length, tour, _t) = min(results.items(), key=lambda kv: kv[1][0])
    idx = {n: i for i, n in enumerate(nodes)}
    deadlines = {}
    for p in parcels:
        i = idx[p.dest]
        deadlines[i] = min(deadlines.get(i, p.deadline), p.deadline)
    if cfg.deadline_refine and len(tour) > 2:
        refined = deadline_refine(tour, D, deadlines, problem.speed_kmh, problem.service_min, cfg.late_penalty)
        if refined != tour:
            tour, method = refined, method + "+deadline"
    dist, arrivals_i, _late = simulate(tour, D, deadlines, problem.speed_kmh, problem.service_min)
    # baseline: first-appearance order of stops in dispatch order
    seen, base = set(), [0]
    for p in sort_parcels(parcels):
        if idx[p.dest] not in seen:
            seen.add(idx[p.dest]); base.append(idx[p.dest])
    baseline = tour_length(base, D)
    # expand to real road path
    full: list[int] = [problem.depot]
    for a, b in zip(tour, tour[1:] + [0]):
        full.extend(reconstruct_path(prevs[a], nodes[a], nodes[b])[1:])
    stops = [nodes[i] for i in tour[1:]]
    arrivals = {nodes[i]: t for i, t in arrivals_i.items()}
    late = [p.id for p in parcels if arrivals[p.dest] > p.deadline]
    # LIFO load plan: last stop is loaded first (deepest); heavier parcels at the bottom of each zone
    seq = []
    for st in reversed(stops):
        for p in merge_sort([x for x in parcels if x.dest == st], key=lambda x: x.weight, reverse=True):
            seq.append((p.id, st, p.volume))
    total_t = dist / problem.speed_kmh * 60 + problem.service_min * len(stops)
    return VehiclePlan(vehicle, parcels, stops, full, dist, baseline, total_t, arrivals, late,
                       sum(p.weight for p in parcels), sum(p.volume for p in parcels), seq, method)


def plan(problem: Problem, cfg: PlannerConfig | None = None) -> Plan:
    cfg = cfg or PlannerConfig()
    t0 = time.perf_counter()
    for p in problem.parcels:
        if p.dest not in problem.network.coords:
            raise ValueError(f"parcel {p.id}: unknown destination node {p.dest}")
    vehicles = problem.vehicles
    parcels = sort_parcels(problem.parcels)                                   # 1. sorting
    max_w, max_v = max(v.max_weight for v in vehicles), max(v.max_volume for v in vehicles)
    rejected = [p for p in parcels if p.weight > max_w or p.volume > max_v]
    cand = [p for p in parcels if p not in rejected]

    fleet_w, fleet_v = sum(v.max_weight for v in vehicles), sum(v.max_volume for v in vehicles)
    used_dp, kv, gv, deferred = False, 0.0, 0.0, []
    if sum(p.weight for p in cand) > fleet_w or sum(p.volume for p in cand) > fleet_v:  # 2. knapsack DP
        used_dp = True
        keep, kv, info = select_parcels(cand, fleet_w, fleet_v, cfg.knapsack_grid)
        gv = info["greedy_value"]
        ks = set(keep)
        deferred = [p for i, p in enumerate(cand) if i not in ks]
        cand = [p for i, p in enumerate(cand) if i in ks]

    caps = [(v.max_weight, v.max_volume) for v in vehicles]                  # 3. FFD fleet sizing
    bins, unplaced = first_fit_decreasing(cand, caps) if cand else ([], [])
    deferred += unplaced
    cand = [p for p in cand if p not in unplaced]
    k = len(bins)
    lb = lower_bound(cand, *caps[0]) if cand else 0

    groups, dropped = ([], [])
    if cand:                                                                 # 4. sweep assignment
        groups, dropped = _sweep_assign(cand, vehicles, k, problem, cfg)
        deferred += dropped

    vps = [_plan_vehicle(problem, vehicles[i], g, cfg) for i, g in enumerate(groups) if g]  # 5-7
    delivered = sum(len(v.parcels) for v in vps)
    total_km = sum(v.distance_km for v in vps)
    base_km = sum(v.baseline_km for v in vps)
    stats = {
        "n_parcels": len(problem.parcels), "n_delivered": delivered, "n_deferred": len(deferred),
        "n_rejected": len(rejected), "ffd_bins": k, "lower_bound": lb, "vehicles_used": len(vps),
        "knapsack_used": used_dp, "knapsack_value": kv, "greedy_value": gv,
        "total_km": total_km, "baseline_km": base_km,
        "saving_pct": 100 * (base_km - total_km) / base_km if base_km else 0.0,
        "on_time": delivered - sum(len(v.late_parcels) for v in vps),
        "makespan_min": max((v.time_min for v in vps), default=0.0),
        "plan_seconds": time.perf_counter() - t0,
    }
    return Plan(vps, deferred, rejected, stats)


def plan_to_dict(pl: Plan) -> dict:
    return {
        "stats": pl.stats,
        "vehicles": [{
            "id": v.vehicle.id, "method": v.method, "stops": v.stops, "road_path": v.road_path,
            "distance_km": round(v.distance_km, 3), "baseline_km": round(v.baseline_km, 3),
            "time_min": round(v.time_min, 1), "load_kg": round(v.load_weight, 2),
            "load_litres": round(v.load_volume, 1), "late_parcels": v.late_parcels,
            "arrivals_min": {str(k): round(t, 1) for k, t in v.arrivals.items()},
            "load_sequence": [{"parcel": a, "stop": b, "litres": c} for a, b, c in v.load_sequence],
            "parcels": [p.id for p in v.parcels]} for v in pl.vehicle_plans],
        "deferred": [p.id for p in pl.deferred], "rejected": [p.id for p in pl.rejected]}
