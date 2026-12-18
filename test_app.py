import unittest
from streamlit.testing.v1 import AppTest

class ShoppingUI(unittest.TestCase):
    def start(self):
        at = AppTest.from_file("app.py",default_timeout=40).run()
        self.assertFalse(at.exception)
        return at

    def button(self,at,label):
        return next(b for b in at.button if b.label == label)

    def test_click_purchase_flow(self):
        at=self.start()
        self.button(at,"Find coffee within ₹580").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(len([b for b in at.button if b.label=="Add to cart"]),4)
        self.button(at,"Add to cart").click().run()
        self.assertFalse(at.exception)
        self.assertFalse(at.session_state.shopping_session.orders)
        self.button(at,"Confirm order").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(len(at.session_state.shopping_session.orders),1)
        self.assertIsNone(at.session_state.shopping_session.cart)
        self.assertTrue(any("BB-0001" in x.value for x in at.caption))

    def test_budget_and_chat_flow(self):
        at=self.start()
        at.chat_input[0].set_value("Find coffee below ₹500").run()
        self.assertFalse(at.exception)
        self.assertTrue(all(b.disabled for b in at.button if b.label=="Add to cart"))
        at.chat_input[0].set_value("Find coffee within ₹580").run()
        self.assertFalse(at.exception)
        self.assertTrue(any(not b.disabled for b in at.button if b.label=="Add to cart"))
        at.chat_input[0].set_value("Add the cheapest offer").run()
        self.assertFalse(at.exception)
        self.button(at,"Remove").click().run()
        self.assertFalse(at.exception)
        self.assertIsNone(at.session_state.shopping_session.cart)
        self.assertFalse(at.session_state.shopping_session.orders)

    def test_optional_research_and_separate_journeys(self):
        at=self.start()
        self.assertTrue(at.toggle[0].value)
        self.assertFalse(any(e.label=="How to present this to your guide" for e in at.expander))
        self.assertEqual(at.radio[0].value,"My shopping")
        self.assertTrue(any("Research problem" in m.value for m in at.markdown))
        at.toggle[0].set_value(False).run()
        self.assertFalse(any("Research problem" in m.value for m in at.markdown))
        self.button(at,"Find coffee within ₹580").click().run()
        self.button(at,"Add to cart").click().run()
        self.button(at,"Confirm order").click().run()
        self.assertEqual(len(at.session_state.shopping_session.orders),1)
        at.toggle[0].set_value(True).run()
        self.assertFalse(at.exception)
        self.assertTrue(any("Research problem" in m.value for m in at.markdown))
        self.assertTrue(any("Proposed solution" in m.value for m in at.markdown))
        self.assertTrue(any("₹1,665" in m.value for m in at.markdown))
        at.radio[0].set_value("Ordinary agent").run()
        self.assertFalse(at.exception)
        self.button(at,"Find coffee within ₹580").click().run()
        self.assertEqual(len([b for b in at.button if b.label=="Add to cart"]),1)
        self.button(at,"Add to cart").click().run()
        self.button(at,"Confirm order").click().run()
        self.assertEqual(at.session_state.guided_ordinary.orders[0]["seller_code"],"A")
        at.radio[0].set_value("Proposed agent").run()
        self.assertFalse(at.exception)
        self.button(at,"Find coffee within ₹580").click().run()
        for month in range(3):
            self.assertEqual(len([b for b in at.button if b.label=="Add to cart"]),1)
            self.button(at,"Add to cart").click().run()
            self.button(at,"Confirm order").click().run()
            self.assertFalse(at.exception)
            if month<2:self.button(at,"Find next month's offer").click().run()
        self.assertEqual(len(at.session_state.guided_proposed.orders),3)
        self.assertEqual(len(at.session_state.guided_ordinary.orders),1)
        self.assertEqual(len(at.session_state.shopping_session.orders),1)
        at.toggle[0].set_value(False).run()
        self.assertFalse(at.exception)
        self.assertFalse(any("Research problem" in m.value for m in at.markdown))
        self.assertEqual(len(at.session_state.shopping_session.orders),1)

if __name__ == "__main__":
    unittest.main()
