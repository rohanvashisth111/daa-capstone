import itertools, random, sys, os, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from courier.sorting import merge_sort, counting_sort
from courier.graph import dijkstra, floyd_warshall, distance_matrix, prim_mst
from courier.generator import make_city, make_problem
from courier.tsp import held_karp, brute_force, mst_two_approx, nearest_neighbor, two_opt, tour_length
from courier.knapsack import knapsack_2d, greedy_by_density, select_parcels
from courier.binpacking import first_fit_decreasing, first_fit, lower_bound
from courier.models import Parcel


def random_metric(m, seed):
    net = make_city(5, 5, seed=seed)
    rng = random.Random(seed)
    nodes = rng.sample(net.nodes, m + 1)
    return distance_matrix(net, nodes)[0]


class TestSorting(unittest.TestCase):
    def test_matches_builtin_and_is_stable(self):
        rng = random.Random(0)
        data = [(rng.randint(0, 9), i) for i in range(500)]
        self.assertEqual(merge_sort(data, key=lambda x: x[0]), sorted(data, key=lambda x: x[0]))
        self.assertEqual(merge_sort(data, key=lambda x: x[0], reverse=True),
                         sorted(data, key=lambda x: x[0], reverse=True))
    def test_counting_sort(self):
        data = [3, 1, 2, 3, 1]
        self.assertEqual(counting_sort(data, lambda x: x, 1, 3), [1, 1, 2, 3, 3])
        self.assertEqual(counting_sort(data, lambda x: x, 1, 3, reverse=True), [3, 3, 2, 1, 1])
    def test_empty_single(self):
        self.assertEqual(merge_sort([]), []); self.assertEqual(merge_sort([5]), [5])


class TestGraph(unittest.TestCase):
    def test_dijkstra_equals_floyd_warshall(self):
        net = make_city(5, 5, seed=3)
        nodes, fw = floyd_warshall(net)
        for i in (0, 7, 24):
            dist, _ = dijkstra(net, nodes[i])
            for j, n in enumerate(nodes):
                self.assertAlmostEqual(dist[n], fw[i][j], places=9)
    def test_city_connected(self):
        for s in range(5):
            self.assertTrue(make_city(6, 6, seed=s).is_connected())
    def test_mst_weight_matches_bruteforce_small(self):
        D = random_metric(5, 1)
        _, w = prim_mst(D)
        n = len(D); best = float("inf")
        edges = [(i, j) for i in range(n) for j in range(i + 1, n)]
        for sub in itertools.combinations(edges, n - 1):
            p = list(range(n))
            def f(x):
                while p[x] != x: x = p[x]
                return x
            ok = True
            for a, b in sub:
                ra, rb = f(a), f(b)
                if ra == rb: ok = False; break
                p[ra] = rb
            if ok: best = min(best, sum(D[a][b] for a, b in sub))
        self.assertAlmostEqual(w, best, places=9)


class TestTSP(unittest.TestCase):
    def test_held_karp_is_optimal(self):
        for s in range(5):
            D = random_metric(7, s)
            self.assertAlmostEqual(held_karp(D)[0], brute_force(D)[0], places=9)
    def test_tours_are_permutations(self):
        D = random_metric(9, 2)
        for t in (nearest_neighbor(D), mst_two_approx(D), two_opt(nearest_neighbor(D), D), held_karp(D)[1]):
            self.assertEqual(sorted(t), list(range(len(D)))); self.assertEqual(t[0], 0)
    def test_two_approximation_bound(self):
        for s in range(15):
            D = random_metric(8, s)
            opt = held_karp(D)[0]
            self.assertLessEqual(tour_length(mst_two_approx(D), D), 2 * opt + 1e-9)
    def test_two_opt_never_worse(self):
        D = random_metric(10, 4); t = nearest_neighbor(D)
        self.assertLessEqual(tour_length(two_opt(t, D), D), tour_length(t, D) + 1e-9)


def P(i, w, v, val=1):
    return Parcel(f"P{i}", 1, w, v, priority=val)


class TestKnapsack(unittest.TestCase):
    def test_matches_bruteforce_on_grid_aligned_items(self):
        rng = random.Random(5)
        for _ in range(10):
            items = [P(i, rng.randint(1, 9), rng.randint(1, 9), rng.choice([1, 2, 3])) for i in range(9)]
            cw = cv = 20
            idx, val = knapsack_2d(items, cw, cv, grid=20)
            best = 0
            for mask in range(1 << 9):
                w = sum(items[i].weight for i in range(9) if mask >> i & 1)
                v = sum(items[i].volume for i in range(9) if mask >> i & 1)
                if w <= cw and v <= cv: best = max(best, sum(items[i].value for i in range(9) if mask >> i & 1))
            self.assertAlmostEqual(val, best)
            self.assertAlmostEqual(sum(items[i].value for i in idx), val)
    def test_selection_is_feasible_and_not_worse_than_greedy(self):
        rng = random.Random(9)
        for _ in range(10):
            items = [P(i, rng.uniform(.5, 12), rng.uniform(5, 80), rng.choice([1, 2, 3])) for i in range(40)]
            idx, val, info = select_parcels(items, 100, 700)
            self.assertLessEqual(sum(items[i].weight for i in idx), 100 + 1e-6)
            self.assertLessEqual(sum(items[i].volume for i in idx), 700 + 1e-6)
            self.assertAlmostEqual(val, sum(items[i].value for i in idx))
            self.assertGreaterEqual(val + 1e-9, greedy_by_density(items, 100, 700)[1])


class TestBinPacking(unittest.TestCase):
    def test_ffd_feasible_and_bounded(self):
        rng = random.Random(2)
        items = [P(i, rng.uniform(1, 30), rng.uniform(10, 200)) for i in range(40)]
        caps = [(100, 600)] * 40
        bins, unplaced = first_fit_decreasing(items, caps)
        self.assertEqual(unplaced, [])
        self.assertEqual(sum(len(b) for b in bins), 40)
        for b in bins:
            self.assertLessEqual(sum(i.weight for i in b), 100 + 1e-9)
            self.assertLessEqual(sum(i.volume for i in b), 600 + 1e-9)
        lb = lower_bound(items, 100, 600)
        self.assertGreaterEqual(len(bins), lb)
        self.assertLessEqual(len(bins), 2 * lb)


if __name__ == "__main__":
    unittest.main()
