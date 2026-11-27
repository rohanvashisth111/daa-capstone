"""Synthetic city / parcel generation and JSON (de)serialisation."""
from __future__ import annotations
import json
import math
import random
from .graph import RoadNetwork
from .models import Parcel, Vehicle, Problem


def make_city(rows: int = 8, cols: int = 8, spacing_km: float = 1.2,
              drop_prob: float = 0.15, seed: int = 1) -> RoadNetwork:
    """Jittered grid. A random spanning tree guarantees connectivity; other
    streets are kept with probability (1 - drop_prob); edge weights model road
    winding (1.0-1.3 x straight line)."""
    rng = random.Random(seed)
    net = RoadNetwork()
    for r in range(rows):
        for c in range(cols):
            net.add_node(r * cols + c, (c + rng.uniform(-.25, .25)) * spacing_km,
                         (r + rng.uniform(-.25, .25)) * spacing_km, f"Block-{r}{c}")
    cand = []
    for r in range(rows):
        for c in range(cols):
            u = r * cols + c
            if c + 1 < cols:
                cand.append((u, u + 1))
            if r + 1 < rows:
                cand.append((u, u + cols))
    rng.shuffle(cand)
    parent = list(range(rows * cols))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for u, v in cand:
        (x1, y1), (x2, y2) = net.coords[u], net.coords[v]
        w = math.hypot(x1 - x2, y1 - y2) * rng.uniform(1.0, 1.3)
        ru, rv = find(u), find(v)
        if ru != rv:
            parent[ru] = rv
            net.add_edge(u, v, w)
        elif rng.random() > drop_prob:
            net.add_edge(u, v, w)
    return net


def make_parcels(net: RoadNetwork, depot: int, n: int, seed: int = 1) -> list[Parcel]:
    rng = random.Random(seed)
    dests = [x for x in net.nodes if x != depot]
    parcels = []
    for i in range(n):
        pr = rng.choices([1, 2, 3], weights=[6, 3, 1])[0]
        lo, hi = {3: (90, 180), 2: (180, 300), 1: (300, 480)}[pr]
        parcels.append(Parcel(
            id=f"P{i + 1:03d}", dest=rng.choice(dests),
            weight=round(rng.uniform(0.5, 12.0), 1),
            volume=round(rng.uniform(5, 80), 1),
            priority=pr, deadline=float(rng.randrange(lo, hi, 5))))
    return parcels


def make_problem(n_parcels: int = 40, n_vehicles: int = 3, rows: int = 8, cols: int = 8,
                 seed: int = 1, max_weight: float = 120, max_volume: float = 800) -> Problem:
    net = make_city(rows, cols, seed=seed)
    depot = (rows // 2) * cols + cols // 2
    return Problem(net, depot, make_parcels(net, depot, n_parcels, seed + 100),
                   [Vehicle(f"VAN-{i + 1}", max_weight, max_volume) for i in range(n_vehicles)])


def problem_to_dict(p: Problem) -> dict:
    return {
        "depot": p.depot, "speed_kmh": p.speed_kmh, "service_min": p.service_min,
        "nodes": [{"id": n, "x": round(p.network.coords[n][0], 4),
                   "y": round(p.network.coords[n][1], 4), "name": p.network.names[n]}
                  for n in p.network.nodes],
        "edges": [{"u": u, "v": v, "km": round(w, 4)} for u, v, w in p.network.edges()],
        "vehicles": [vars(v) for v in p.vehicles],
        "parcels": [vars(x) if hasattr(x, "__dict__") else
                    {"id": x.id, "dest": x.dest, "weight": x.weight, "volume": x.volume,
                     "priority": x.priority, "deadline": x.deadline} for x in p.parcels],
    }


def problem_from_dict(d: dict) -> Problem:
    net = RoadNetwork()
    for n in d["nodes"]:
        net.add_node(n["id"], n["x"], n["y"], n.get("name"))
    for e in d["edges"]:
        net.add_edge(e["u"], e["v"], e.get("km"))
    if not net.is_connected():
        raise ValueError("road network must be connected")
    return Problem(net, d["depot"], [Parcel(**x) for x in d["parcels"]],
                   [Vehicle(**v) for v in d["vehicles"]],
                   d.get("speed_kmh", 30.0), d.get("service_min", 4.0))


def save_problem(p: Problem, path: str) -> None:
    with open(path, "w") as f:
        json.dump(problem_to_dict(p), f, indent=1)


def load_problem(path: str) -> Problem:
    with open(path) as f:
        return problem_from_dict(json.load(f))
