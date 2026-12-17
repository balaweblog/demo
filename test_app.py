"""Streamlit smoke tests for the interactive guide demonstration."""
import unittest
from streamlit.testing.v1 import AppTest


class TestApp(unittest.TestCase):
    def test_interactive_controls(self):
        app = AppTest.from_file("app.py", default_timeout=30).run()
        self.assertFalse(app.exception)
        self.assertTrue(any(m.label == "Expected payment" and m.value == "₹1,665.00"
                            for m in app.metric))
        app.sidebar.slider[0].set_value(70).run()
        self.assertFalse(app.exception)
        self.assertTrue(any(m.label == "Expected payment" and m.value == "₹1,642.50"
                            for m in app.metric))
        app.radio[0].set_value(500).run()
        self.assertFalse(app.exception)
        self.assertTrue(any(m.label == "Eligible orders completed" and m.value == "N/A (0 eligible)"
                            for m in app.metric))
        app.slider[0].set_value(60).run()
        self.assertFalse(app.exception)


if __name__ == "__main__":
    unittest.main()
