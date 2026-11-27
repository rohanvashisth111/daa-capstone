#!/usr/bin/env python3
"""Reproduces every table/figure in the report. Writes output/benchmarks/results.json + PNGs.
Run from the project root:  python benchmarks/run_benchmarks.py   (about 1-2 minutes)
"""
import dataclasses, json, math, os, random, statistics as st, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from courier.sorting import merge_sort
from courier.graph import floyd_warshall, distance_matrix
from courier.generator import make_city, make_problem
from courier.tsp import solve_route
from courier.knapsack import select_parcels, greedy_by_density
from courier.binpacking import first_fit, first_fit_decreasing, lower_bound
from courier.models import Parcel
from courier.planner import plan, PlannerConfig

OUT = os.path.join(os.path.dirname(__file__), "..", "output", "benchmarks")
os.makedirs(OUT, exist_ok=True)
R = {}
mean = lambda xs: sum(xs) / len(xs)


def timeit(fn):
    t = time.perf_counter(); r = fn(); return r, time.perf_counter() - t


# A. sorting ---------------------------------------------------------------
rows = []
for n in (1000, 5000, 20000, 50000):
    rng = random.Random(n)
    data = [(rng.randint(1, 3), rng.random()) for _ in range(n)]
    a, ta = timeit(lambda: merge_sort(data, key=lambda x: (-x[0], x[1])))
    b, tb = timeit(lambda: sorted(data, key=lambda x: (-x[0], x[1])))
    rows.append({"n": n, "merge_s": ta, "builtin_s": tb, "correct": a == b})
R["sorting"] = rows
print("sorting", rows)

# B. Dijkstra vs Floyd-Warshall -----------------------------------------------
rows = []
for side in (6, 8, 10, 12):
    net = make_city(side, side, seed=side)
    (D1, _), td = timeit(lambda: distance_matrix(net, net.nodes))
    (nodes, D2), tf = timeit(lambda: floyd_warshall(net))
    ok = all(abs(D1[i][j] - D2[i][j]) < 1e-9 for i in range(len(nodes)) for j in range(len(nodes)))
    rows.append({"nodes": side * side, "edges": len(net.edges()), "dijkstra_all_s": td, "floyd_s": tf, "equal": ok})
R["shortest_paths"] = rows
print("sp", rows)

# C. TSP small: ratio to optimum -------------------------------------------------
def rand_D(m, seed, side=10):
    net = make_city(side, side, seed=seed)
    nodes = random.Random(seed).sample(net.nodes, m + 1)
    return distance_matrix(net, nodes)[0]

methods = ["nearest_neighbor", "mst_2approx", "nn_2opt", "mst_2opt"]
rows = []
for m in (6, 8, 10, 12):
    ratios = {k: [] for k in methods}; hk_t = []; times = {k: [] for k in methods}
    for s in range(15):
        D = rand_D(m, 1000 * m + s)
        res, lb = solve_route(D, exact_limit=12)
        opt = res["held_karp"][0]; hk_t.append(res["held_karp"][2])
        for k in methods:
            ratios[k].append(res[k][0] / opt); times[k].append(res[k][2])
    rows.append({"stops": m, "held_karp_s": mean(hk_t),
                 **{f"{k}_mean": mean(v) for k, v in ratios.items()},
                 **{f"{k}_max": max(v) for k, v in ratios.items()},
                 "mst_2approx_within_2": max(ratios["mst_2approx"]) <= 2.0})
R["tsp_small"] = rows
print("tsp small", rows)

# D. TSP large: ratio to MST lower bound ------------------------------------------
rows = []
for m in (20, 50, 100, 200):
    ratios = {k: [] for k in methods}; times = {k: [] for k in methods}
    for s in range(4):
        D = rand_D(m, 5000 + m + s, side=16)
        res, lb = solve_route(D, exact_limit=0)
        for k in methods:
            ratios[k].append(res[k][0] / lb); times[k].append(res[k][2])
    rows.append({"stops": m, **{f"{k}_ratio_lb": mean(v) for k, v in ratios.items()},
                 **{f"{k}_s": mean(v) for k, v in times.items()}})
R["tsp_large"] = rows
print("tsp large", rows)

# E. knapsack ---------------------------------------------------------------------
def kn_items(seed, big):
    rng = random.Random(seed)
    if big:
        return [Parcel(f"P{i}", 1, rng.uniform(8, 45), rng.uniform(40, 300), rng.choice([1, 2, 3])) for i in range(30)]
    return [Parcel(f"P{i}", 1, rng.uniform(.5, 12), rng.uniform(5, 80), rng.choice([1, 2, 3])) for i in range(40)]

rows = []
for label, big in (("small parcels (0.5-12 kg)", False), ("large parcels (8-45 kg)", True)):
    gains, wins, ties, tms = [], 0, 0, []
    for s in range(30):
        items = kn_items(s, big)
        (idx, val, info), t = timeit(lambda: select_parcels(items, 100, 700, 100))
        g = greedy_by_density(items, 100, 700)[1]
        gains.append((val - g) / g if g else 0)
        wins += val > g + 1e-9; ties += abs(val - g) <= 1e-9; tms.append(t)
    rows.append({"scenario": label, "trials": 30, "dp_better": wins, "tie": ties,
                 "mean_gain_pct": 100 * mean(gains), "max_gain_pct": 100 * max(gains), "mean_s": mean(tms)})
R["knapsack"] = rows
grid_rows = []
items = kn_items(1, False)
for g in (50, 100, 200, 300):
    (idx, val, info), t = timeit(lambda: select_parcels(items, 100, 700, g))
    grid_rows.append({"grid": g, "seconds": t, "dp_raw_value": info["dp_raw_value"], "dp_value": info["dp_value"]})
R["knapsack_grid"] = grid_rows
print("knap", rows, grid_rows)

# F. bin packing --------------------------------------------------------------------
ff_b, ffd_b, lbs = [], [], []
for s in range(30):
    rng = random.Random(s)
    items = [Parcel(f"P{i}", 1, rng.uniform(1, 30), rng.uniform(10, 220), 1) for i in range(60)]
    caps = [(100, 700)] * 60
    ff_b.append(len(first_fit(items, caps)[0])); ffd_b.append(len(first_fit_decreasing(items, caps)[0]))
    lbs.append(lower_bound(items, 100, 700))
R["binpacking"] = {"trials": 30, "first_fit_mean": mean(ff_b), "ffd_mean": mean(ffd_b), "lower_bound_mean": mean(lbs),
                   "ffd_equals_lb": sum(a == b for a, b in zip(ffd_b, lbs)),
                   "ffd_within_lb_plus_1": sum(a <= b + 1 for a, b in zip(ffd_b, lbs))}
print("bin", R["binpacking"])

# G. end-to-end scaling ---------------------------------------------------------------
rows = []
for n in (20, 50, 100, 200):
    vans = max(2, math.ceil(n / 13))
    pr = make_problem(n, vans, rows=10, cols=10, seed=n)
    pl, t = timeit(lambda: plan(pr))
    s = pl.stats
    rows.append({"parcels": n, "vehicles_used": s["vehicles_used"], "total_km": s["total_km"],
                 "baseline_km": s["baseline_km"], "saving_pct": s["saving_pct"], "seconds": t,
                 "on_time": s["on_time"], "delivered": s["n_delivered"], "deferred": s["n_deferred"]})
R["end_to_end"] = rows
print("e2e", rows)

# H. deadline refinement ablation (tight deadlines) ----------------------------------------
res = {"with": {"km": [], "late": []}, "without": {"km": [], "late": []}}
for s in range(10):
    pr = make_problem(50, 4, rows=8, cols=8, seed=200 + s)
    pr.parcels = [dataclasses.replace(p, deadline=round(p.deadline * 0.28)) for p in pr.parcels]
    for name, flag in (("with", True), ("without", False)):
        pl = plan(pr, PlannerConfig(deadline_refine=flag))
        res[name]["km"].append(pl.stats["total_km"])
        res[name]["late"].append(pl.stats["n_delivered"] - pl.stats["on_time"])
R["deadline_ablation"] = {k: {"mean_km": mean(v["km"]), "mean_late_parcels": mean(v["late"])} for k, v in res.items()}
print("deadline", R["deadline_ablation"])

json.dump(R, open(os.path.join(OUT, "results.json"), "w"), indent=1)

# figures ------------------------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(6.4, 4))
xs = [r["stops"] for r in R["tsp_small"]]
for k, lab in zip(methods, ["Nearest neighbour", "MST 2-approx", "NN + 2-opt", "MST + 2-opt"]):
    ax.plot(xs, [r[f"{k}_mean"] for r in R["tsp_small"]], marker="o", label=lab)
ax.axhline(1, color="k", lw=.8, ls="--"); ax.axhline(2, color="r", lw=.8, ls=":", label="2-approx bound")
ax.set_xlabel("stops per route"); ax.set_ylabel("tour length / optimum (mean of 15)")
ax.set_title("Route quality vs exact Held-Karp"); ax.legend(fontsize=8); fig.tight_layout()
fig.savefig(os.path.join(OUT, "tsp_quality.png"), dpi=150); plt.close(fig)

fig, ax = plt.subplots(figsize=(6.4, 4))
ms = [r["stops"] for r in R["tsp_small"]]
ax.semilogy(ms, [r["held_karp_s"] for r in R["tsp_small"]], "o-", label="Held-Karp (exact, DP)")
big = {r["stops"]: r for r in R["tsp_large"]}
ax.semilogy([20, 50, 100, 200], [big[m]["mst_2opt_s"] + big[m]["mst_2approx_s"] for m in (20, 50, 100, 200)],
            "s-", label="MST + 2-opt (approx.)")
ax.set_xlabel("stops per route"); ax.set_ylabel("seconds (log)"); ax.set_title("Exact vs approximate runtime")
ax.legend(); fig.tight_layout(); fig.savefig(os.path.join(OUT, "tsp_runtime.png"), dpi=150); plt.close(fig)

fig, ax = plt.subplots(figsize=(6.4, 4))
ns = [r["parcels"] for r in R["end_to_end"]]
ax.bar([str(n) for n in ns], [r["baseline_km"] for r in R["end_to_end"]], width=.4, align="edge", label="Dispatch-order baseline")
ax.bar([str(n) for n in ns], [r["total_km"] for r in R["end_to_end"]], width=-.4, align="edge", label="Optimised plan")
ax.set_xlabel("parcels"); ax.set_ylabel("total distance (km)"); ax.set_title("End-to-end distance saving"); ax.legend()
fig.tight_layout(); fig.savefig(os.path.join(OUT, "distance_saving.png"), dpi=150); plt.close(fig)
print("done")
