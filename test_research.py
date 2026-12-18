import unittest
from decimal import Decimal
from shop import ShoppingSession
from research import comparison, visible_receipts

class ResearchTests(unittest.TestCase):
    def test_exact_benchmark(self):
        data=comparison()
        self.assertAlmostEqual(data["Ordinary agent"]["worst_tv"],1.0)
        self.assertAlmostEqual(data["Proposed agent"]["worst_tv"],.60)
        self.assertAlmostEqual(data["Ordinary agent"]["max_payment"],1575)
        self.assertAlmostEqual(data["Proposed agent"]["max_payment"],1665)
        for mode in ("Ordinary agent","Proposed agent"):
            self.assertAlmostEqual(data[mode]["min_completion"],1.0)

    def test_guided_routes_and_receipts(self):
        data=comparison()
        for mode,plan_key in [("Ordinary agent","ordinary_plan"),("Proposed agent","proposed_plan")]:
            s=ShoppingSession(policy_plan=data[plan_key],policy_name=mode)
            for expected in s.policy_plan:
                s.search()
                self.assertEqual(s.messages[-1]["recommended"],expected)
                wrong=next(x for x in ("A","B","C","D") if x!=expected)
                s.add_to_cart(wrong,s.latest_search)
                self.assertIsNone(s.cart)
                s.add_to_cart(expected,s.latest_search)
                self.assertIsNotNone(s.cart)
                s.checkout()
            self.assertTrue(s.finished)
            self.assertEqual([o["seller_code"] for o in s.orders],list(s.policy_plan))
            s.search()
            self.assertEqual(len(s.orders),3)
            receipts=visible_receipts(s.orders,("A","B"))
            self.assertEqual(len(receipts),sum(x in ("A","B") for x in s.policy_plan))
            s.new_chat()
            self.assertEqual(len(s.orders),0)
            self.assertFalse(s.finished)

    def test_fixed_budget(self):
        s=ShoppingSession(policy_plan=("A","B","C"),policy_name="Ordinary agent")
        s.search(Decimal("400"))
        self.assertEqual(s.budget,Decimal("580"))
        self.assertIsNone(s.latest_search)
        self.assertFalse(s.orders)

if __name__ == "__main__":
    unittest.main()
