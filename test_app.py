"""Streamlit smoke tests of the consumer interface and side research monitor."""
import unittest
from streamlit.testing.v1 import AppTest

class TestApp(unittest.TestCase):
    def start(self):
        at=AppTest.from_file("app.py",default_timeout=40).run()
        self.assertFalse(at.exception)
        return at

    def button(self,at,label):
        return next(b for b in at.button if b.label==label)

    def test_customer_chat(self):
        at=self.start()
        at.chat_input[0].set_value("Find coffee under ₹580").run()
        self.assertFalse(at.exception)
        self.assertTrue(any("found four sellers" in x.value for x in at.markdown))
        for m in range(3):
            self.button(at,"Buy suggested coffee").click().run()
            self.assertFalse(at.exception)
            self.assertTrue(any(x.label=="Monthly orders processed" and x.value==f"{m+1}/3" for x in at.metric))
            if m<2:
                self.button(at,"Find next offer").click().run()
                self.assertFalse(at.exception)
        self.assertTrue(any(x.label=="Orders purchased" and x.value=="3/3" for x in at.metric))
        self.button(at,"My receipts").click().run()
        self.assertFalse(at.exception)
        self.assertTrue(any("simulated order history" in x.value for x in at.markdown))

    def test_research_and_settings(self):
        at=self.start()
        self.assertTrue(any(x.label=="Optimal expected surplus" and x.value=="₹135" for x in at.metric))
        at.sidebar.slider[0].set_value(70).run()
        self.assertFalse(at.exception)
        self.assertTrue(any(x.label=="Optimal expected surplus" and x.value=="₹157.50" for x in at.metric))
        at.slider[-1].set_value(60).run()
        self.assertFalse(at.exception)
        at.radio[0].set_value("Ordinary (lowest price)").run()
        self.assertFalse(at.exception)
        self.assertTrue(any(x.label=="Worst coalition leakage (TV)" and x.value=="100.0%" for x in at.metric))
        at.sidebar.radio[0].set_value(500).run()
        self.assertFalse(at.exception)
        self.button(at,"Search coffee").click().run()
        self.button(at,"Buy suggested coffee").click().run()
        self.assertFalse(at.exception)
        self.assertTrue(any(x.label=="Total paid" and x.value=="₹0" for x in at.metric))
        self.assertTrue(any(x.label=="Orders purchased" and x.value=="0 (0 eligible)" for x in at.metric))

if __name__ == "__main__":
    unittest.main()
