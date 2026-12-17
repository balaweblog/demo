"""Streamlit interaction tests for the simulated marketplace."""
import unittest
from streamlit.testing.v1 import AppTest

class TestApp(unittest.TestCase):
    def start(self):
        at=AppTest.from_file("app.py",default_timeout=40).run()
        self.assertFalse(at.exception)
        return at

    def button(self,at,label):
        return next(b for b in at.button if b.label==label)

    def metric(self,at,label,value):
        self.assertTrue(any(x.label==label and x.value==value for x in at.metric))

    def test_marketplace_checkout(self):
        at=self.start()
        at.text_input[0].set_value("Classic coffee under ₹580")
        self.button(at,"Search").click().run()
        self.assertFalse(at.exception)
        self.assertTrue(any("Roast House" in x.value for x in at.markdown))
        self.assertTrue(any("found four sellers" in x.value for x in at.markdown))
        for m in range(3):
            self.button(at,"Add recommended offer").click().run()
            self.assertFalse(at.exception)
            self.metric(at,"Cart","1 item")
            self.button(at,"Confirm checkout").click().run()
            self.assertFalse(at.exception)
            self.metric(at,"Monthly orders processed",f"{m+1}/3")
            self.metric(at,"Cart","Empty")
            if m<2:
                self.button(at,"Find next offer").click().run()
                self.assertFalse(at.exception)
        self.metric(at,"Orders purchased","3/3")
        self.assertTrue(any("SIM-03" in x.value for x in at.caption))

    def test_cancel_and_no_implicit_checkout(self):
        at=self.start()
        at.chat_input[0].set_value("Confirm checkout").run()
        self.metric(at,"Monthly orders processed","0/3")
        self.button(at,"Search coffee").click().run()
        self.button(at,"Add recommended offer").click().run()
        self.button(at,"Remove from cart").click().run()
        self.metric(at,"Cart","Empty")
        self.metric(at,"Total paid","₹0")
        self.assertFalse(at.exception)

    def test_search_scope_and_budget(self):
        at=self.start()
        at.text_input[0].set_value("Laptop")
        self.button(at,"Search").click().run()
        self.assertTrue(any("No results found" in x.value for x in at.info))
        at.text_input[0].set_value("Coffee under ₹400")
        self.button(at,"Search").click().run()
        self.assertTrue(any("requested limit is lower" in x.value for x in at.markdown))
        self.metric(at,"Cart","Empty")
        self.assertFalse(at.exception)

    def test_research_and_settings(self):
        at=self.start()
        self.metric(at,"Optimal expected surplus","₹135")
        at.sidebar.slider[0].set_value(70).run()
        self.metric(at,"Optimal expected surplus","₹157.50")
        at.slider[-1].set_value(60).run()
        self.assertFalse(at.exception)
        at.radio[0].set_value("Ordinary (lowest price)").run()
        self.metric(at,"Worst coalition leakage (TV)","100.0%")
        at.sidebar.radio[0].set_value(500).run()
        self.button(at,"Search coffee").click().run()
        self.button(at,"Review blocked offer").click().run()
        self.button(at,"Skip this month").click().run()
        self.assertFalse(at.exception)
        self.metric(at,"Total paid","₹0")
        self.metric(at,"Orders purchased","0 (0 eligible)")
        self.metric(at,"Monthly orders processed","1/3")

if __name__ == "__main__":
    unittest.main()
