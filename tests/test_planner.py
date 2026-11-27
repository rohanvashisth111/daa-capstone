import sys, os, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from courier.generator import make_problem
from courier.planner import plan


class TestPlanner(unittest.TestCase):
    def check(self, problem):
        pl = plan(problem)
        ids = [p.id for v in pl.vehicle_plans for p in v.parcels] + [p.id for p in pl.deferred] + [p.id for p in pl.rejected]
        self.assertEqual(sorted(ids), sorted(p.id for p in problem.parcels))   # each parcel exactly once
        for vp in pl.vehicle_plans:
            self.assertLessEqual(vp.load_weight, vp.vehicle.max_weight + 1e-9)
            self.assertLessEqual(vp.load_volume, vp.vehicle.max_volume + 1e-9)
            self.assertEqual(vp.road_path[0], problem.depot); self.assertEqual(vp.road_path[-1], problem.depot)
            self.assertEqual(set(vp.stops), {p.dest for p in vp.parcels})
            # road path is made of real edges
            adj = {u: {v for v, _ in problem.network.adj[u]} for u in problem.network.adj}
            for a, b in zip(vp.road_path, vp.road_path[1:]):
                self.assertIn(b, adj[a])
            # LIFO: loading order is exact reverse of stop order -> zero re-handling
            seq_stops = []
            for _, st, _ in vp.load_sequence:
                if not seq_stops or seq_stops[-1] != st: seq_stops.append(st)
            self.assertEqual(seq_stops, list(reversed(vp.stops)))
            self.assertLessEqual(vp.distance_km, vp.baseline_km + 1e-6)
        return pl

    def test_normal(self):
        pl = self.check(make_problem(40, 3, seed=1)); self.assertEqual(pl.deferred, [])
    def test_overloaded_triggers_knapsack(self):
        pl = self.check(make_problem(70, 2, seed=3, max_weight=100, max_volume=700))
        self.assertTrue(pl.stats["knapsack_used"]); self.assertGreater(len(pl.deferred), 0)
        # deferred parcels should be of lower priority on average than delivered ones
        dp = sum(p.priority for p in pl.deferred) / len(pl.deferred)
        kp = sum(p.priority for v in pl.vehicle_plans for p in v.parcels) / pl.stats["n_delivered"]
        self.assertLess(dp, kp)
    def test_many_seeds(self):
        for s in range(5): self.check(make_problem(25, 3, seed=s))
    def test_empty(self):
        pl = plan(make_problem(0, 2)); self.assertEqual(pl.vehicle_plans, [])


if __name__ == "__main__":
    unittest.main()
