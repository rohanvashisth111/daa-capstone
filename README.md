# Intelligent Courier Planning System (Capstone Prototype)

Given parcels and a road network, the planner produces an **ordered route per vehicle**
and an **optimised packing / loading plan**. It combines four algorithm families:

| Family | Where it is used | Code |
|---|---|---|
| Sorting | dispatch order (merge sort), priority buckets (counting sort), angular sweep | `courier/sorting.py` |
| Dynamic programming | 2-D 0/1 knapsack (what to ship), Held-Karp (exact route) | `knapsack.py`, `tsp.py` |
| Graph algorithms | Dijkstra distance matrix, Floyd-Warshall check, Prim MST | `graph.py` |
| Approximation | First Fit Decreasing, MST 2-approximation TSP, 2-opt | `binpacking.py`, `tsp.py` |

Pipeline: sort -> knapsack selection (only if overloaded) -> FFD fleet sizing -> sweep assignment
-> Dijkstra -> route (Held-Karp / MST / NN / 2-opt + deadline refinement) -> LIFO cargo layout.

## Quick start
```bash
pip install -r requirements.txt            # only matplotlib (for figures)
python main.py --input data/sample_input.json
python main.py --input data/sample_overloaded.json --out output/overloaded
python main.py --parcels 80 --vehicles 4 --seed 7
python -m unittest discover -s tests -v    # 17 tests
python benchmarks/run_benchmarks.py        # regenerates output/benchmarks (about 10 s)
node report/build_report.js                # optional: rebuild the .docx report
```
Each run writes `plan.txt`, `plan.json`, `routes.png`, `loading.png` to `--out` (default `output/`).

## Layout
```
main.py            CLI
courier/           the library (one module per algorithm family + planner)
tests/             unit + integration tests (brute-force and reference checks)
benchmarks/        reproduces every table/figure in the report
data/              sample problem files (JSON)
output/            example plans, figures, benchmark results
report/            Capstone_Report.docx / .pdf and the script that builds them
```

## Input format (JSON)
`depot`, `speed_kmh`, `service_min`, `nodes[{id,x,y,name}]`, `edges[{u,v,km}]`,
`vehicles[{id,max_weight,max_volume}]`, `parcels[{id,dest,weight,volume,priority(1-3),deadline(min)}]`.
The road network must be connected.

## Known limitations
Sweep assignment is a heuristic; deadlines are soft (penalty-based local search); cargo is modelled by
weight/volume + LIFO order, not 3-D geometry; data is synthetic. See report section 7.2.

**Before submitting:** fill the placeholders (name, ID, course, supervisor, institution, date) on the
report's title page, in `report/build_report.js` (then rerun it) or directly in the .docx.
