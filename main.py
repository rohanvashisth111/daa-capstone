#!/usr/bin/env python3
"""Courier planner CLI.

  python main.py --demo                       # generate a city + 40 parcels, plan, save outputs
  python main.py --input data/sample_input.json
  python main.py --parcels 80 --vehicles 4 --seed 7
"""
import argparse
import json
import os
from courier.generator import make_problem, load_problem, save_problem
from courier.planner import plan, plan_to_dict, PlannerConfig
from courier.visualize import plot_routes, plot_loading


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", help="problem JSON (see data/sample_input.json)")
    ap.add_argument("--demo", action="store_true", help="use a generated 40-parcel scenario")
    ap.add_argument("--parcels", type=int, default=40)
    ap.add_argument("--vehicles", type=int, default=3)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", default="output")
    ap.add_argument("--no-deadline-refine", action="store_true")
    ap.add_argument("--no-plots", action="store_true")
    a = ap.parse_args()

    problem = load_problem(a.input) if a.input else make_problem(a.parcels, a.vehicles, seed=a.seed)
    os.makedirs(a.out, exist_ok=True)
    result = plan(problem, PlannerConfig(deadline_refine=not a.no_deadline_refine))
    text = result.summary(problem)
    print(text)
    with open(os.path.join(a.out, "plan.txt"), "w") as f:
        f.write(text + "\n")
    with open(os.path.join(a.out, "plan.json"), "w") as f:
        json.dump(plan_to_dict(result), f, indent=1)
    if not a.no_plots:
        plot_routes(problem, result, os.path.join(a.out, "routes.png"))
        plot_loading(result, os.path.join(a.out, "loading.png"))
    print(f"\nSaved plan.txt, plan.json" + ("" if a.no_plots else ", routes.png, loading.png") + f" to {a.out}/")


if __name__ == "__main__":
    main()
