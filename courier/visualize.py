"""Matplotlib figures: route map and cargo-bay load plan."""
from __future__ import annotations
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

COLORS = ["#e6194b", "#3cb44b", "#4363d8", "#f58231", "#911eb4", "#008080", "#9a6324", "#800000"]


def plot_routes(problem, plan, path: str) -> None:
    net = problem.network
    fig, ax = plt.subplots(figsize=(9, 8))
    for u, v, _ in net.edges():
        (x1, y1), (x2, y2) = net.coords[u], net.coords[v]
        ax.plot([x1, x2], [y1, y2], color="#d0d0d0", lw=1, zorder=1)
    for n, (x, y) in net.coords.items():
        ax.scatter(x, y, s=8, color="#b0b0b0", zorder=2)
    for i, vp in enumerate(plan.vehicle_plans):
        c = COLORS[i % len(COLORS)]
        xs = [net.coords[n][0] for n in vp.road_path]
        ys = [net.coords[n][1] for n in vp.road_path]
        ax.plot(xs, ys, color=c, lw=2.2, alpha=.85, zorder=3, label=f"{vp.vehicle.id} ({vp.distance_km:.1f} km)")
        for k, s in enumerate(vp.stops, 1):
            x, y = net.coords[s]
            ax.scatter(x, y, s=170, color=c, edgecolor="white", zorder=4)
            ax.text(x, y, str(k), ha="center", va="center", fontsize=7, color="white", zorder=5, weight="bold")
    dx, dy = net.coords[problem.depot]
    ax.scatter(dx, dy, marker="*", s=420, color="black", zorder=6, label="Depot")
    ax.set_aspect("equal"); ax.set_xlabel("km"); ax.set_ylabel("km")
    ax.set_title("Optimised delivery routes (numbers = visiting order)")
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1)); fig.tight_layout()
    fig.savefig(path, dpi=140, bbox_inches="tight"); plt.close(fig)


def plot_loading(plan, path: str) -> None:
    n = max(len(plan.vehicle_plans), 1)
    fig, axes = plt.subplots(n, 1, figsize=(10, 1.9 * n + .6), squeeze=False)
    for ax, vp in zip(axes[:, 0], plan.vehicle_plans):
        order = {s: i for i, s in enumerate(vp.stops)}
        x = 0.0
        for pid, stop, vol in vp.load_sequence:
            c = COLORS[order[stop] % len(COLORS)]
            ax.barh(0, vol, left=x, color=c, edgecolor="white", height=.6)
            if vol > vp.vehicle.max_volume * .035:
                ax.text(x + vol / 2, 0, pid[1:], ha="center", va="center", fontsize=6, color="white")
            x += vol
        ax.set_xlim(0, vp.vehicle.max_volume); ax.set_yticks([])
        ax.set_title(f"{vp.vehicle.id}: {vp.load_volume:.0f}/{vp.vehicle.max_volume:.0f} L "
                     f"({100*vp.load_volume/vp.vehicle.max_volume:.0f}%) - left = front (last stop), "
                     "right = rear door (first stop)", fontsize=8, loc="left")
    axes[-1, 0].set_xlabel("cargo-bay volume (litres)")
    fig.tight_layout(); fig.savefig(path, dpi=140, bbox_inches="tight"); plt.close(fig)
