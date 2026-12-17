"""Streamlit smoke tests for the guided consumer journey."""
import unittest
from streamlit.testing.v1 import AppTest

class TestApp(unittest.TestCase):
    def test_walkthrough(self):
        at=AppTest.from_file("app.py",default_timeout=30).run()
        self.assertFalse(at.exception)
        steps=at.sidebar.radio[0].options
        # All five scenes are reachable and render without runtime errors.
        for step in steps[1:]:
            at.sidebar.radio[0].set_value(step).run()
            self.assertFalse(at.exception)
        self.assertTrue(any(m.label == "Optimal expected surplus" and m.value == "₹135.00" for m in at.metric))
        at.sidebar.slider[0].set_value(70).run()
        self.assertFalse(at.exception)
        self.assertTrue(any(m.label == "Optimal expected surplus" and m.value == "₹157.50" for m in at.metric))
        at.sidebar.radio[1].set_value(500).run()
        self.assertFalse(at.exception)
        at.slider[0].set_value(60).run()
        self.assertFalse(at.exception)
        at.sidebar.radio[0].set_value(steps[1]).run()
        self.assertFalse(at.exception)
        self.assertTrue(any(m.label == "Total paid so far" and m.value == "₹0.00" for m in at.metric))
        at.sidebar.radio[0].set_value(steps[3]).run()
        self.assertTrue(any(m.label=="Eligible orders filled" and m.value=="N/A (0 eligible)" for m in at.metric))

if __name__ == "__main__":
    unittest.main()
