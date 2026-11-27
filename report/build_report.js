// Builds report/Capstone_Report.docx from output/benchmarks/results.json (run: node report/build_report.js)
const fs = require("fs"), path = require("path");
const D = require("docx");
const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, ImageRun, Footer, AlignmentType,
  HeadingLevel, LevelFormat, BorderStyle, WidthType, ShadingType, PageNumber, PageBreak } = D;
const root = path.join(__dirname, "..");
const R = JSON.parse(fs.readFileSync(path.join(root, "output/benchmarks/results.json")));
const demo = JSON.parse(fs.readFileSync(path.join(root, "output/demo/plan.json"))).stats;
const ovl = JSON.parse(fs.readFileSync(path.join(root, "output/overloaded/plan.json"))).stats;
const f = (x, d = 2) => Number(x).toFixed(d);
const ms = (s) => (s * 1000 < 10 ? f(s * 1000, 2) : f(s * 1000, 1)) + " ms";
const W = 9026; // A4 content width (DXA) with 1" margins
const FONT = "Calibri";

function runs(text, base = {}) {
  return text.split(/(\*\*[^*]+\*\*|`[^`]+`)/).filter(Boolean).map(t =>
    t.startsWith("**") ? new TextRun({ ...base, text: t.slice(2, -2), bold: true })
      : t.startsWith("`") ? new TextRun({ ...base, text: t.slice(1, -1), font: "Consolas", size: 20 })
        : new TextRun({ ...base, text: t }));
}
const P = (t, o = {}) => new Paragraph({ children: runs(t), spacing: { after: 120, line: 276 }, alignment: o.align || AlignmentType.JUSTIFIED, ...o.p });
const H1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(t)] });
const H2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(t)] });
const B = (t) => new Paragraph({ numbering: { reference: "bul", level: 0 }, children: runs(t), spacing: { after: 60, line: 276 } });
const CAP = (t) => new Paragraph({ children: [new TextRun({ text: t, italics: true, size: 20 })], alignment: AlignmentType.CENTER, spacing: { after: 200 } });
const CODE = (lines) => lines.map(l => new Paragraph({ children: [new TextRun({ text: l, font: "Consolas", size: 19 })],
  shading: { type: ShadingType.CLEAR, fill: "F2F2F2" }, spacing: { after: 0 }, indent: { left: 200 } }));
const GAP = () => new Paragraph({ spacing: { after: 120 }, children: [] });

const border = { style: BorderStyle.SINGLE, size: 4, color: "BBBBBB" };
const borders = { top: border, bottom: border, left: border, right: border };
function table(head, rows, widths) {
  const sum = widths.reduce((a, b) => a + b, 0);
  const cell = (t, w, hd, i) => new TableCell({
    borders, width: { size: w, type: WidthType.DXA },
    shading: hd ? { type: ShadingType.CLEAR, fill: "DCE6F1" } : undefined,
    margins: { top: 60, bottom: 60, left: 100, right: 100 },
    children: [new Paragraph({ alignment: i === 0 ? AlignmentType.LEFT : AlignmentType.CENTER,
      children: runs(String(t), { size: 19, bold: hd })})] });
  return new Table({ width: { size: sum, type: WidthType.DXA }, columnWidths: widths,
    rows: [new TableRow({ tableHeader: true, children: head.map((h, i) => cell(h, widths[i], true, i)) }),
      ...rows.map(r => new TableRow({ children: r.map((c, i) => cell(c, widths[i], false, i)) }))] });
}
function img(file, wPx, hPx, widthPt = 440) {
  const h = Math.round(widthPt * hPx / wPx);
  return new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 120, after: 60 }, keepNext: true,
    children: [new ImageRun({ type: "png", data: fs.readFileSync(path.join(root, file)), transformation: { width: widthPt, height: h },
      altText: { title: file, description: file, name: file } })] });
}

// ----- derived numbers -----
const s = R.sorting, sp = R.shortest_paths, ts = R.tsp_small, tl = R.tsp_large, kn = R.knapsack, bp = R.binpacking, e2e = R.end_to_end, da = R.deadline_ablation;
const sortRatio = f(s[s.length - 1].merge_s / s[s.length - 1].builtin_s, 0);
const spRatio = f(sp[3].floyd_s / sp[3].dijkstra_all_s, 1);
const daDist = f(100 * (da.with.mean_km / da.without.mean_km - 1), 1);
const daLate = f(100 * (1 - da.with.mean_late_parcels / da.without.mean_late_parcels), 0);
const minSave = f(Math.min(...e2e.map(r => r.saving_pct)), 0), maxSave = f(Math.max(...e2e.map(r => r.saving_pct)), 0);

const C = [];
// ----- title page -----
C.push(new Paragraph({ spacing: { before: 2400 }, alignment: AlignmentType.CENTER, children: [new TextRun({ text: "CAPSTONE PROJECT REPORT", size: 26, bold: true, color: "555555" })] }));
C.push(new Paragraph({ spacing: { before: 400, after: 200 }, alignment: AlignmentType.CENTER, children: [new TextRun({ text: "Intelligent Courier Planning System", size: 52, bold: true })] }));
C.push(new Paragraph({ spacing: { after: 800 }, alignment: AlignmentType.CENTER, children: [new TextRun({ text: "Route generation and packing optimisation using sorting, dynamic programming, graph algorithms and approximation techniques", size: 26, italics: true })] }));
for (const l of ["Submitted by: [Your Name]", "Roll / Enrolment No.: [Your ID]", "Programme / Course: [Programme, Course Code]", "Supervisor: [Supervisor Name]", "Institution: [Your Institution]", "Date: [Submission Date]"])
  C.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 100 }, children: [new TextRun({ text: l, size: 24 })] }));
C.push(new Paragraph({ children: [new PageBreak()] }));

// ----- abstract -----
C.push(H1("Abstract"));
C.push(P("Last-mile delivery combines several hard optimisation problems: which parcels to load, how to fit them into vehicles, which vehicle serves which area, and in what order to visit the stops. This project builds a working prototype of a courier planning system that takes a list of parcels and a road network and produces (i) an ordered route for each vehicle and (ii) a packing and loading plan. The pipeline deliberately integrates four algorithmic families: **sorting** (stable merge sort and counting sort for dispatch ordering), **dynamic programming** (a two-dimensional 0/1 knapsack for parcel selection and the Held-Karp algorithm for exact routing), **graph algorithms** (Dijkstra, Floyd-Warshall and Prim's minimum spanning tree) and **approximation techniques** (First Fit Decreasing bin packing, an MST-based 2-approximation for the travelling salesman problem, and 2-opt local search)."));
C.push(P(`The prototype is written in Python with no third-party dependency other than matplotlib for figures, is covered by 17 automated tests, and ships with a reproducible benchmark suite. On synthetic city scenarios of 20 to 200 parcels it reduces total driving distance by ${minSave}% to ${maxSave}% compared with visiting stops in dispatch order, plans a 200-parcel day in about ${ms(e2e[3].seconds)}, and its 2-opt routes are on average within ${f(100 * (ts[3].mst_2opt_mean - 1), 1)}% to ${f(100 * (ts[2].nn_2opt_mean - 1), 1)}% of the proven optimum on 10-12 stop routes.`));

// ----- 1 intro -----
C.push(H1("1. Introduction"));
C.push(H2("1.1 Motivation"));
C.push(P("A courier company starts each day with a depot, a fleet with limited capacity and a pile of parcels with different sizes, priorities and deadlines. Poor decisions cost money directly (fuel, driver hours) and indirectly (late express parcels, vans leaving with unused space, drivers digging through the cargo area for the right box). These decisions are interdependent but are usually solved by hand or by separate tools."));
C.push(H2("1.2 Problem statement"));
C.push(P("Given a road network with a depot, a set of parcels (destination, weight, volume, priority, deadline) and a fleet of vehicles (weight and volume capacity), produce:"));
C.push(B("a **selection** of parcels to ship today if the fleet cannot carry everything, favouring high-priority parcels;"));
C.push(B("an **assignment** of parcels to vehicles that respects capacity and keeps each vehicle's stops geographically compact;"));
C.push(B("an **ordered route** for each vehicle over the real road network that is as short as possible and respects deadlines where it can;"));
C.push(B("a **cargo loading order** that lets the driver unload each stop without moving other parcels."));
C.push(H2("1.3 Objectives"));
C.push(B("Implement each algorithm from first principles (not by calling a solver library) so the behaviour and complexity can be analysed."));
C.push(B("Compose them into one pipeline in which every stage's output is the next stage's input."));
C.push(B("Validate correctness with tests against brute force and reference algorithms, and measure quality and runtime empirically."));

// ----- 2 architecture -----
C.push(H1("2. System Architecture"));
C.push(P("The planner is a seven-stage pipeline. The table lists each stage with the algorithm used, its complexity and the module that implements it."));
C.push(table(["#", "Stage", "Algorithm", "Complexity", "Module"], [
  ["1", "Dispatch ordering", "Stable merge sort (counting sort for priority classes)", "O(n log n)", "sorting.py"],
  ["2", "Parcel selection", "2-D 0/1 knapsack DP + residual fill vs greedy", "O(n·W·V)", "knapsack.py"],
  ["3", "Fleet sizing", "First Fit Decreasing bin packing (approx.)", "O(n²) / O(n log n) sort", "binpacking.py"],
  ["4", "Vehicle assignment", "Polar-angle sweep around depot, soft load balance", "O(n log n)", "planner.py"],
  ["5", "Distance matrix", "Dijkstra from every stop (heap)", "O(k (V+E) log V)", "graph.py"],
  ["6", "Route", "Held-Karp DP (≤12 stops) / MST 2-approx / NN / 2-opt / deadline hill-climb", "O(m²2^m) / O(m²)", "tsp.py"],
  ["7", "Cargo layout", "LIFO ordering by reversed stop sequence", "O(n log n)", "planner.py"],
], [400, 1500, 3326, 2000, 1800]));
C.push(CAP("Table 1. Pipeline stages."));
C.push(P("Stage 2 only runs when total demand exceeds fleet capacity. Stage 3 answers 'how many vehicles do we need?' without regard to geography; stage 4 then distributes parcels geographically using that number. Stages 5-6 run independently per vehicle. The code is organised so that each module has a single responsibility and the planner (`planner.py`) is the only place where they meet."));
C.push(img("output/demo/routes.png", 1308, 1106, 360));
C.push(CAP(`Figure 1. Routes planned for the 40-parcel demo scenario (${f(demo.total_km, 1)} km in total, ${demo.vehicles_used} vans).`));

// ----- 3 algorithms -----
C.push(H1("3. Algorithm Design"));
C.push(H2("3.1 Sorting"));
C.push(P("Parcels are sorted by (priority descending, deadline ascending, weight descending, id) using a hand-written **stable top-down merge sort** (O(n log n), O(n) extra space). Stability matters: ties keep their input order, so the plan is deterministic. Keys are computed once per element rather than at every comparison. A **counting sort** (O(n + k)) is provided for small integer keys such as the three priority classes. Merge sort is reused wherever ordering is needed: sorting parcels by polar angle in the sweep, by size in First Fit Decreasing, and by weight inside each cargo zone."));
C.push(H2("3.2 Graph algorithms"));
C.push(P("The city is an undirected weighted graph (a jittered street grid with some streets removed, edge weight = straight-line distance × a winding factor between 1.0 and 1.3). Connectivity is guaranteed by first building a random spanning tree."));
C.push(B("**Dijkstra** with a binary heap and lazy deletion computes shortest road distances from a stop to all nodes in O((V+E) log V). Running it from the depot and each stop yields the distance matrix D used by the route solvers, plus predecessor maps to expand each hop into the actual sequence of road junctions."));
C.push(B("**Floyd-Warshall** (O(V³)) is implemented as an independent all-pairs reference; tests and benchmarks confirm it returns the same distances as Dijkstra."));
C.push(B("**Prim's algorithm** (dense, O(n²)) builds the minimum spanning tree of the stops. It serves two roles: the basis of the TSP 2-approximation and, through its weight, a lower bound on the optimal tour."));
C.push(P("Because D contains shortest-path distances, it satisfies the triangle inequality d(a,c) ≤ d(a,b) + d(b,c). That property is what makes the approximation guarantee in Section 3.5 valid."));
C.push(H2("3.3 Dynamic programming: parcel selection"));
C.push(P("When demand exceeds fleet capacity the system must decide which parcels to ship. Each parcel i has weight w_i, volume v_i and a profit p_i derived from its priority (standard 10, priority 25, express 60). With total capacities (W, V) this is a two-constraint 0/1 knapsack. Let dp[i][w][v] be the best profit using the first i parcels within w weight units and v volume units:"));
C.push(...CODE(["dp[i][w][v] = max( dp[i-1][w][v],  dp[i-1][w - w_i][v - v_i] + p_i )"]));
C.push(GAP());
C.push(P("The implementation keeps a single 2-D table updated in place (iterating w downwards, so each item is used once) and stores one bit per item and cell to reconstruct the chosen set. Time is O(n·W·V) with W and V the grid resolutions (default 100 × 100). Weights and volumes are **rounded up** to grid units so that every DP-feasible set is genuinely feasible."));
C.push(P("**A finding during development.** Rounding up wastes on average half a grid cell per selected parcel, and in testing this made the plain DP *worse* than a simple greedy baseline (about 4.6% lower value at grid 100, still 1.75% lower at grid 300). Rather than hide this, the final selector (`select_parcels`) (a) refills any slack using the true, unrounded residual capacity, (b) does the same for the greedy solution, and (c) returns the better of the two. The result is never worse than greedy by construction, while the DP part provides the better answer when capacity is tight relative to parcel size (Section 6.5)."));
C.push(H2("3.4 Approximation: bin packing for fleet sizing"));
C.push(P("The minimum number of vehicles is a (vector) bin packing problem, which is NP-hard. Each parcel is reduced to the size max(w_i / W_cap, v_i / V_cap) and **First Fit Decreasing** (FFD) places items, largest first, into the first vehicle with room. For one-dimensional bin packing FFD uses at most 11/9·OPT + 6/9 bins (Dósa, 2007). A volume/weight lower bound ⌈max(Σw/W, Σv/V)⌉ is computed alongside so the report can show how close the plan is to the theoretical minimum. In this prototype the 2-D reduction is a heuristic and the 11/9 bound is only proven for the 1-D case."));
C.push(H2("3.5 Routing: exact, approximate and heuristic"));
C.push(P("Visiting a vehicle's m stops and returning to the depot is the travelling salesman problem (TSP). The planner runs several methods and keeps the shortest result:"));
C.push(B("**Held-Karp dynamic programming** (exact). State (S, j) is the cheapest path that starts at the depot, visits exactly the stop set S and ends at j. Time O(m²·2^m), memory O(m·2^m); used when a route has at most 12 stops."));
C.push(B("**MST 2-approximation.** Build the MST of the stops and depot, walk it in preorder and shortcut repeated visits. Deleting one edge of an optimal tour leaves a spanning tree, so MST ≤ OPT. A full walk around the tree costs 2·MST and shortcutting never lengthens it under the triangle inequality, so the tour is at most 2·OPT."));
C.push(B("**Nearest neighbour** (greedy, O(m²)) as a fast baseline."));
C.push(B("**2-opt local search.** Repeatedly reverse a segment of the tour when that shortens it, until no such reversal exists. It is applied to both the nearest-neighbour and MST tours."));
C.push(H2("3.6 Deadline-aware refinement"));
C.push(P("The distance-optimal tour ignores deadlines. A final hill-climbing step (segment reversal and single-stop relocation) minimises distance + λ · total lateness, where lateness is computed by simulating the route at the vehicle speed with a fixed service time per stop (λ = 1 km per late minute by default). This is a heuristic with no optimality guarantee; its trade-off is measured in Section 6.7."));
C.push(H2("3.7 Vehicle assignment and cargo layout"));
C.push(P("**Assignment.** Parcels are sorted by the polar angle of their destination around the depot (merge sort) and dealt to vehicles in that order. A vehicle is filled until it hits a hard capacity limit or a soft target slightly above the average load, which keeps routes balanced and each vehicle in one angular sector. A parcel that does not fit the current vehicle goes to the first vehicle with room; if none has room it is deferred to the next trip."));
C.push(P("**Cargo layout.** Parcels are loaded in the reverse of the delivery order (last-in, first-out), so the first stop's parcels sit nearest the rear door. Within each stop zone heavier parcels are loaded first so they end up at the bottom. By construction unloading never requires moving another stop's parcels; a test asserts this property for every plan."));
C.push(img("output/demo/loading.png", 1385, 868, 400));
C.push(CAP("Figure 2. Cargo-bay load plan for the demo scenario. Colours group parcels by stop; the rear door is on the right."));

// ----- 4 implementation -----
C.push(H1("4. Implementation"));
C.push(P("The prototype is a Python 3.9+ package. It has a command-line interface, JSON input/output, plots, unit tests and a benchmark script."));
C.push(...CODE(["courier_planner/", "  main.py                 CLI entry point", "  courier/", "    models.py             Parcel, Vehicle, Problem", "    graph.py              RoadNetwork, Dijkstra, Floyd-Warshall, Prim", "    sorting.py            merge sort, counting sort, dispatch order", "    knapsack.py           2-D knapsack DP, greedy baseline, hybrid selector", "    binpacking.py         First Fit, First Fit Decreasing, lower bound", "    tsp.py                Held-Karp, NN, MST 2-approx, 2-opt, deadline refine", "    planner.py            the seven-stage pipeline and plan report", "    generator.py          synthetic cities/parcels, JSON load/save", "    visualize.py          route map and cargo-bay figures", "  tests/                  17 unit and integration tests", "  benchmarks/             reproduces every table in this report", "  data/                   sample inputs (normal and overloaded fleet)", "  output/                 generated plans, figures, benchmark results", "  report/                 this report and the script that builds it"]));
C.push(GAP());
C.push(P("**Testing.** The 17 tests check, among other things: merge sort equals Python's `sorted` and is stable; Dijkstra equals Floyd-Warshall on every pair; Prim's MST weight equals an exhaustive search on small graphs; Held-Karp equals brute force over all permutations; the MST tour is never worse than twice the optimum on 15 random instances; 2-opt never lengthens a tour; the knapsack equals exhaustive search on small grid-aligned instances and never returns an infeasible set; FFD is feasible and at most twice the lower bound; and for end-to-end plans every parcel appears exactly once (delivered, deferred or rejected), capacities hold, road paths use real edges and the load order is a valid LIFO order."));

// ----- 5 setup -----
C.push(H1("5. Experimental Setup"));
C.push(P("All experiments use synthetic data from a seeded generator, so they are repeatable (`python benchmarks/run_benchmarks.py`). Cities are jittered street grids (6×6 to 16×16 junctions at 1.2 km spacing). Parcels have weights of 0.5-12 kg, volumes of 5-80 L, and a priority mix of 60% standard, 30% priority and 10% express with deadlines of 300-480, 180-300 and 90-180 minutes respectively. Vans carry 120 kg and 800 L unless stated; speed is 30 km/h with 4 minutes of service per stop. Timings are wall-clock measurements of pure Python on one machine, so absolute values will differ elsewhere but the ratios are informative."));

// ----- 6 results -----
C.push(H1("6. Results and Analysis"));
C.push(H2("6.1 End-to-end behaviour"));
C.push(P(`On the 40-parcel demo, FFD showed that ${demo.ffd_bins} vans are needed (matching the lower bound of ${demo.lower_bound}); the planned routes total ${f(demo.total_km, 1)} km against ${f(demo.baseline_km, 1)} km for visiting stops in dispatch order (${f(demo.saving_pct, 1)}% saving), with all ${demo.on_time} parcels on time. In the overloaded scenario (70 parcels, two 100 kg vans) the knapsack stage selected ${ovl.n_delivered} parcels and deferred ${ovl.n_deferred}; the delivered set has a much higher average priority than the deferred set (verified by a test).`));
C.push(table(["Parcels", "Vans used", "Optimised (km)", "Baseline (km)", "Saving", "Planning time", "On time"],
  e2e.map(r => [r.parcels, r.vehicles_used, f(r.total_km, 1), f(r.baseline_km, 1), f(r.saving_pct, 1) + "%", ms(r.seconds), `${r.on_time}/${r.delivered}`]),
  [1100, 1200, 1500, 1500, 1100, 1426, 1200]));
C.push(CAP("Table 2. End-to-end results by problem size (10×10 city)."));
C.push(img("output/benchmarks/distance_saving.png", 960, 600, 340));
C.push(CAP("Figure 3. Total distance, optimised plan vs dispatch-order baseline."));
C.push(P("**Caveat on the baseline.** Dispatch order (priority, then deadline) is a deliberately naive reference that ignores geography, so the percentage saving is large. A fairer comparison is against plain nearest-neighbour routing: in Section 6.4 nearest-neighbour tours were 7-14% longer than optimal on small routes, and 2-opt removes most of that."));

C.push(H2("6.2 Sorting"));
C.push(table(["n", "Merge sort", "Built-in sorted", "Same result"], s.map(r => [r.n, ms(r.merge_s), ms(r.builtin_s), r.correct ? "yes" : "NO"]), [1500, 2500, 2500, 2526]));
C.push(CAP("Table 3. Sorting parcels by the dispatch key."));
C.push(P(`Growth is consistent with O(n log n). The hand-written sort is about ${sortRatio}× slower than Python's C-implemented Timsort at n = 50,000, which is expected and irrelevant at courier scale (hundreds of parcels). It is implemented for the educational objective, not for speed.`));

C.push(H2("6.3 Shortest paths"));
C.push(table(["Junctions", "Streets", "n × Dijkstra", "Floyd-Warshall", "Identical"], sp.map(r => [r.nodes, r.edges, ms(r.dijkstra_all_s), ms(r.floyd_s), r.equal ? "yes" : "NO"]), [1500, 1500, 2000, 2200, 1826]));
C.push(CAP("Table 4. All-pairs shortest paths."));
C.push(P(`Both algorithms return identical matrices. On sparse road graphs, repeated Dijkstra scales better than cubic Floyd-Warshall (${spRatio}× faster at 144 junctions, and the gap widens with size), which is why the planner uses Dijkstra and only from the stops it needs rather than from all nodes.`));

C.push(H2("6.4 Route quality and runtime"));
C.push(table(["Stops", "Held-Karp time", "Nearest neighbour", "MST 2-approx", "NN + 2-opt", "MST + 2-opt", "Worst MST 2-approx"],
  ts.map(r => [r.stops, ms(r.held_karp_s), f(r.nearest_neighbor_mean, 3), f(r.mst_2approx_mean, 3), f(r.nn_2opt_mean, 3), f(r.mst_2opt_mean, 3), f(r.mst_2approx_max, 3)]),
  [900, 1400, 1400, 1300, 1250, 1250, 1526]));
C.push(CAP("Table 5. Mean tour length ÷ proven optimum over 15 random instances per size (1.000 = optimal)."));
C.push(img("output/benchmarks/tsp_quality.png", 960, 600, 330));
C.push(CAP("Figure 4. Quality of heuristic routes relative to Held-Karp."));
C.push(P(`The MST 2-approximation was never worse than 2× optimal (worst observed ${f(Math.max(...ts.map(r => r.mst_2approx_max)), 2)}×), consistent with the proof, and in practice it lands 11-19% above optimal on average, far better than its worst-case guarantee. 2-opt closes almost all of the remaining gap: the mean excess is at most ${f(100 * (Math.max(...ts.map(r => Math.min(r.nn_2opt_mean, r.mst_2opt_mean))) - 1), 1)}% for the better of the two 2-opt variants. Held-Karp's time grows by roughly a factor of 6-8 for every two extra stops (${ms(ts[2].held_karp_s)} at 10 stops, ${ms(ts[3].held_karp_s)} at 12), which is the exponential 2^m behaviour and the reason it is capped at 12 stops.`));
C.push(table(["Stops", "NN ÷ LB", "MST 2-approx ÷ LB", "NN + 2-opt ÷ LB", "MST + 2-opt ÷ LB", "MST + 2-opt time"],
  tl.map(r => [r.stops, f(r.nearest_neighbor_ratio_lb, 2), f(r.mst_2approx_ratio_lb, 2), f(r.nn_2opt_ratio_lb, 2), f(r.mst_2opt_ratio_lb, 2), ms(r.mst_2opt_s + r.mst_2approx_s)]),
  [1000, 1400, 1800, 1700, 1700, 1426]));
C.push(CAP("Table 6. Larger routes: tour length ÷ MST lower bound (mean of 4 instances; optimum unknown)."));
C.push(P("For 20-200 stops the optimum is unavailable, so lengths are compared with the MST weight, which is a valid but loose lower bound on the optimum. Since 2-opt tours were within about 1% of optimal on the small instances in Table 5, ratios of 1.25-1.34 mostly reflect the looseness of the bound and overstate the true gap to optimal; they show relative ordering (2-opt clearly beats NN alone, which beats the MST walk alone) rather than absolute quality. Even 200-stop routes are solved in a few tens of milliseconds, whereas exact solving is infeasible."));
C.push(img("output/benchmarks/tsp_runtime.png", 960, 600, 330));
C.push(CAP("Figure 5. Exponential exact solver versus near-linear heuristic growth."));

C.push(H2("6.5 Parcel selection (knapsack)"));
C.push(table(["Scenario (30 trials each)", "DP better than greedy", "Tie", "Mean gain", "Best gain", "Mean time"],
  kn.map(r => [r.scenario, `${r.dp_better}/${r.trials}`, `${r.tie}/${r.trials}`, f(r.mean_gain_pct, 2) + "%", f(r.max_gain_pct, 1) + "%", ms(r.mean_s)]),
  [2600, 1500, 1000, 1200, 1200, 1526]));
C.push(CAP("Table 7. Hybrid DP selector versus density-greedy baseline (capacity 100 kg / 700 L)."));
C.push(P(`Honest reading: greedy by value density is already strong on these random instances, and the DP strictly improved on it in only ${kn[0].dp_better} of 30 and ${kn[1].dp_better} of 30 trials. When it does win, the gain can be material (up to ${f(kn[1].max_gain_pct, 1)}% when parcels are large relative to the van, where greedy's early choices block better combinations). Because the selector returns the better of both, it is never worse. The cost is small (tens of milliseconds). The grid resolution also matters: at grid ${R.knapsack_grid[0].grid} the raw DP value was ${R.knapsack_grid[0].dp_raw_value} versus ${R.knapsack_grid[2].dp_raw_value} at grid ${R.knapsack_grid[2].grid}, and the residual fill recovers most of that loss at the coarser grid.`));

C.push(H2("6.6 Fleet sizing (bin packing)"));
C.push(table(["Method (30 trials, 60 parcels)", "Mean vans needed"], [
  ["Lower bound ⌈max(Σw/W, Σv/V)⌉", f(bp.lower_bound_mean, 2)], ["First Fit (unsorted)", f(bp.first_fit_mean, 2)], ["First Fit Decreasing", f(bp.ffd_mean, 2)]], [5500, 3526]));
C.push(CAP("Table 8. Vehicles required."));
C.push(P(`FFD matched the lower bound (and is therefore optimal) in ${bp.ffd_equals_lb} of ${bp.trials} trials and was within one vehicle of it in ${bp.ffd_within_lb_plus_1} of ${bp.trials}. Sorting by size before packing helps a little on average (${f(bp.ffd_mean, 2)} vs ${f(bp.first_fit_mean, 2)} vans); the advantage would be larger with heavier-tailed item sizes.`));

C.push(H2("6.7 Effect of deadline-aware refinement"));
C.push(P(`To stress the feature, 10 scenarios of 50 parcels and 4 vans were generated with deadlines compressed to 28% of normal. Without refinement the plans had on average ${f(da.without.mean_late_parcels, 1)} late parcels over ${f(da.without.mean_km, 1)} km. With refinement: ${f(da.with.mean_late_parcels, 1)} late parcels (${daLate}% fewer) over ${f(da.with.mean_km, 1)} km (${daDist}% more distance). The refinement therefore trades distance for punctuality, and λ controls that trade-off; it does not guarantee zero lateness, since some deadlines are infeasible within the capacity and geography.`));

// ----- 7 discussion -----
C.push(H1("7. Discussion"));
C.push(H2("7.1 Why this combination of algorithms"));
C.push(B("**Exact where it is affordable, approximate where it is not.** Held-Karp is optimal but exponential, so it handles short routes; the MST-based approximation has a proven 2× guarantee for any size; 2-opt then recovers practical quality. The planner runs all of them and keeps the shortest, so the distance-optimised tour is never worse than the guaranteed bound (the optional deadline refinement may then trade some distance for punctuality)."));
C.push(B("**Graph preprocessing makes the problem metric.** Replacing raw street distances by shortest-path distances (Dijkstra) is what makes both the 2-approximation proof and 2-opt's logic apply to a real road network."));
C.push(B("**Decomposition keeps each subproblem tractable.** Splitting selection, fleet sizing, assignment and routing turns one intractable joint problem into pieces that are each solved well, at the price of global optimality."));
C.push(H2("7.2 Limitations"));
C.push(B("**Sequential decomposition, no joint optimality.** Assignment is a sweep heuristic with no performance guarantee; a poor split cannot be fixed by good routing. Stops can be served by two vans when capacity forces overflow."));
C.push(B("**Deadlines are soft.** They enter only through the penalty term of a local search; there is no guarantee of feasibility and no true time-window solver."));
C.push(B("**Packing is volumetric.** Cargo is modelled by weight and volume with a LIFO order; parcel dimensions, orientation and stacking stability are not modelled, so a 76%-full van is not proven to physically fit. Real 3-D bin packing is a natural extension."));
C.push(B("**Loose lower bound.** The MST bound makes the large-instance ratios look worse than they are; stronger bounds (1-trees, Held-Karp relaxations) would give tighter quality evidence."));
C.push(B("**Synthetic data and a naive baseline.** Experiments use generated grid cities, constant speeds and a dispatch-order baseline; real traffic, one-way streets and customer time windows are outside the model. The large percentage savings should not be read as predictions for a real fleet."));
C.push(B("**Performance.** Pure Python is used for transparency. Held-Karp is capped at 12 stops here; C/NumPy implementations or Or-opt/Lin-Kernighan moves would scale further."));
C.push(H2("7.3 Future work"));
C.push(B("Vehicle routing with capacity (CVRP) solved jointly, e.g. savings algorithm or large-neighbourhood search instead of sweep-then-route."));
C.push(B("Christofides' algorithm (1.5-approximation) and Or-opt moves; 1-tree lower bounds."));
C.push(B("Time-dependent travel times and hard time windows; re-planning when new parcels arrive during the day."));
C.push(B("3-D packing with dimensions and stacking constraints; a web or map front end."));

// ----- 8 conclusion -----
C.push(H1("8. Conclusion"));
C.push(P(`The project delivers a working courier planner in which sorting, dynamic programming, graph algorithms and approximation techniques each have a distinct, justified role: merge sort orders parcels, a knapsack DP and First Fit Decreasing decide what to ship and how many vans are needed, Dijkstra and Prim supply distances and a lower bound, and Held-Karp, an MST 2-approximation and 2-opt produce the routes. Tests confirm each algorithm against an independent reference, and experiments show that the heuristics are close to optimal on routes small enough to verify, that deadline refinement halves late deliveries at a modest distance cost, and that the whole pipeline plans 200 parcels in well under a second. The main lessons were practical: a naive DP discretisation can lose to a simple greedy rule, so the final design combines them, and strong guarantees (2× for the MST walk) are much weaker than the quality observed in practice. The limitations in Section 7.2 define the clear next steps.`));

// ----- references -----
C.push(H1("References"));
for (const r of [
  "Cormen, T. H., Leiserson, C. E., Rivest, R. L. and Stein, C. (2022). Introduction to Algorithms, 4th ed. MIT Press.",
  "Dijkstra, E. W. (1959). A note on two problems in connexion with graphs. Numerische Mathematik, 1, 269-271.",
  "Prim, R. C. (1957). Shortest connection networks and some generalizations. Bell System Technical Journal, 36(6), 1389-1401.",
  "Floyd, R. W. (1962). Algorithm 97: Shortest path. Communications of the ACM, 5(6), 345.",
  "Held, M. and Karp, R. M. (1962). A dynamic programming approach to sequencing problems. Journal of the SIAM, 10(1), 196-210.",
  "Bellman, R. (1962). Dynamic programming treatment of the travelling salesman problem. Journal of the ACM, 9(1), 61-63.",
  "Croes, G. A. (1958). A method for solving traveling-salesman problems. Operations Research, 6(6), 791-812.",
  "Christofides, N. (1976). Worst-case analysis of a new heuristic for the travelling salesman problem. Technical Report 388, Carnegie Mellon University.",
  "Dósa, G. (2007). The tight bound of First Fit Decreasing bin-packing algorithm is FFD(I) ≤ 11/9 OPT(I) + 6/9. In ESCAPE 2007, LNCS 4614, 1-11.",
  "Kellerer, H., Pferschy, U. and Pisinger, D. (2004). Knapsack Problems. Springer.",
  "Gillett, B. E. and Miller, L. R. (1974). A heuristic algorithm for the vehicle-dispatch problem. Operations Research, 22(2), 340-349.",
]) C.push(new Paragraph({ numbering: { reference: "ref", level: 0 }, children: runs(r), spacing: { after: 80 } }));

// ----- appendix -----
C.push(H1("Appendix A. How to run"));
C.push(...CODE(["pip install -r requirements.txt", "python main.py --input data/sample_input.json        # normal scenario", "python main.py --input data/sample_overloaded.json   # triggers knapsack selection", "python main.py --parcels 80 --vehicles 4 --seed 7    # fresh random scenario", "python -m unittest discover -s tests -v              # 17 tests", "python benchmarks/run_benchmarks.py                  # regenerates all results", "node report/build_report.js                          # rebuilds this report"]));
C.push(GAP());
C.push(H1("Appendix B. Input format"));
C.push(P("A problem file is JSON with `depot` (node id), `speed_kmh`, `service_min`, `nodes` (id, x, y, name), `edges` (u, v, km), `vehicles` (id, max_weight, max_volume) and `parcels` (id, dest, weight, volume, priority 1-3, deadline in minutes). The road network must be connected."));

const doc = new Document({
  creator: "Capstone", title: "Intelligent Courier Planning System",
  styles: {
    default: { document: { run: { font: FONT, size: 22 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 32, bold: true, color: "1F3864" }, paragraph: { spacing: { before: 360, after: 140 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 26, bold: true, color: "2F5496" }, paragraph: { spacing: { before: 240, after: 100 }, keepNext: true, outlineLevel: 1 } },
    ] },
  numbering: { config: [
    { reference: "bul", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 270 } } } }] },
    { reference: "ref", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "[%1]", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 540 } } } }] },
  ] },
  sections: [{ properties: { page: { margin: { top: 1440, right: 1440, bottom: 1440, left: 1440 } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: "Intelligent Courier Planning System  |  Page ", size: 18, color: "777777" }), new TextRun({ children: [PageNumber.CURRENT], size: 18, color: "777777" })] })] }) },
    children: C }],
});
Packer.toBuffer(doc).then(b => { fs.writeFileSync(path.join(__dirname, "Capstone_Report.docx"), b); console.log("report written"); });
