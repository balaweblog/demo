import unittest
from market import *


class TestReceiptModel(unittest.TestCase):
    def test_reference_baselines(self):
        expected = {"Cheapest every month": (1,1575),
                    "Independent uniform": (.875,1687.5),
                    "Same seller, uniform": (.5,1687.5)}
        for name, (tv, payment) in expected.items():
            result = evaluate(baseline_policies()[name])
            self.assertAlmostEqual(result["worst_tv"], tv)
            self.assertAlmostEqual(result["max_payment"], payment)
            self.assertAlmostEqual(result["min_completion"], 1)

    def test_optimal_reference(self):
        policy = solve_policy(.6)
        self.assertAlmostEqual(sum(policy.values()), 1)
        result = evaluate(policy)
        self.assertLessEqual(result["worst_tv"], .6000001)
        self.assertAlmostEqual(result["max_payment"], 1665)
        self.assertAlmostEqual(result["min_surplus"], 135)
        self.assertAlmostEqual(result["min_completion"], 1)
        self.assertIsNone(solve_policy(.49))

    def test_frontier_monotone(self):
        last = float("inf")
        for d in range(50,101,5):
            p = solve_policy(d/100)
            result = evaluate(p)
            self.assertLessEqual(result["max_payment"], last + 1e-7)
            self.assertLessEqual(result["worst_tv"], d/100 + 1e-7)
            last = result["max_payment"]
        self.assertAlmostEqual(last, 1575)

    def test_hard_authority(self):
        for pair in PAIRINGS:
            for seq in SEQUENCES:
                for value in VALUATIONS:
                    res = simulate(seq, value, pair, 60)
                    for row in res["trace"]:
                        self.assertLessEqual(row["Payment"], min(value,CAP))
                    if value == 500:
                        self.assertEqual(res["completed"], 0)
                        self.assertEqual(res["history"], ())

    def test_adaptive_quote_service(self):
        p = {("A","A","A"): 1.0}
        result = simulate(("A","A","A"), 600, ("A","B"), 20)
        self.assertEqual(result["completed"], 1)
        self.assertEqual(result["trace"][1]["Final quote"], 595)
        self.assertEqual(result["trace"][1]["Payment"], 0)
        self.assertAlmostEqual(pair_tv(p, ("A","B"), 20), 1)


if __name__ == "__main__":
    unittest.main()
