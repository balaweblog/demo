import unittest
from decimal import Decimal
from shop import ShoppingSession, seller_quotes, parse_budget

class ShoppingTests(unittest.TestCase):
    def setUp(self):
        self.s = ShoppingSession()

    def test_search_four_sellers(self):
        self.s.handle("Find coffee within ₹580")
        result = self.s.messages[-1]
        self.assertEqual(result["kind"], "offers")
        self.assertEqual(len(result["quotes"]), 4)
        self.assertEqual(result["quotes"][0]["seller"], "Roast House")
        self.assertEqual(result["quotes"][0]["price"], Decimal("525"))

    def test_stage_then_checkout(self):
        self.s.handle("Compare seller offers")
        self.s.add_to_cart("B",self.s.latest_search)
        self.assertEqual(self.s.cart["price"],Decimal("575"))
        self.assertEqual(len(self.s.orders),0)
        self.s.handle("Show my cart")
        self.assertEqual(len(self.s.orders),0)
        cart_id=self.s.cart["cart_id"]
        self.s.checkout(cart_id)
        self.assertIsNone(self.s.cart)
        self.assertEqual(len(self.s.orders),1)
        self.s.checkout(cart_id)
        self.assertEqual(len(self.s.orders),1)
        self.assertEqual(seller_quotes(self.s.month)[0]["seller"],"Brew Bazaar")

    def test_no_purchase_over_budget(self):
        self.s.handle("Coffee below ₹500")
        self.s.add_to_cart("A",self.s.latest_search)
        self.assertIsNone(self.s.cart)
        self.s.checkout()
        self.assertFalse(self.s.orders)

    def test_budget_reduction_removes_cart(self):
        self.s.handle("Find coffee within ₹580")
        self.s.handle("Add seller A")
        self.assertIsNotNone(self.s.cart)
        self.s.handle("Budget of ₹500")
        self.assertIsNone(self.s.cart)
        self.assertFalse(self.s.orders)

    def test_cancel_and_stale_offer(self):
        self.s.search()
        old=self.s.latest_search
        self.s.search(Decimal("580"))
        self.s.add_to_cart("A",old)
        self.assertIsNone(self.s.cart)
        self.s.handle("Add the cheapest offer")
        self.assertIsNotNone(self.s.cart)
        self.s.handle("Cancel order")
        self.assertIsNone(self.s.cart)
        self.assertFalse(self.s.orders)

    def test_old_checkout_cannot_confirm_new_cart(self):
        self.s.search()
        self.s.add_to_cart("A")
        old=self.s.cart["cart_id"]
        self.s.add_to_cart("B")
        self.s.checkout(old)
        self.assertFalse(self.s.orders)

    def test_new_chat_preserves_orders(self):
        self.s.search()
        self.s.add_to_cart("A")
        self.s.checkout()
        self.s.new_chat()
        self.assertFalse(self.s.messages)
        self.assertEqual(len(self.s.orders),1)
        self.assertIsNone(self.s.cart)

    def test_budget_parser(self):
        self.assertEqual(parse_budget("within ₹1,000.50"),Decimal("1000.50"))
        self.assertEqual(parse_budget("under ₹580"), Decimal("579.99"))
        self.assertEqual(parse_budget("budget of Rs. 525"),Decimal("525"))

    def test_unknown_product(self):
        self.s.handle("Find a laptop")
        self.assertIn("currently offers one product", self.s.messages[-1]["content"])
        self.assertIsNone(self.s.cart)

if __name__ == "__main__":
    unittest.main()
