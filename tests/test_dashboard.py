"""Optional acceptance check for the reference publication."""

import unittest
from streamlit.testing.v1 import AppTest
from dashboard.queries import snapshots
from pipeline.utils import WAREHOUSE_FILE


class Dashboard(unittest.TestCase):
    @unittest.skipUnless(WAREHOUSE_FILE.exists(), "Load the reference warehouse first")
    def test_interaction(self):
        day = "2026-09-17"
        if day not in snapshots():
            self.skipTest("Reference publication unavailable")
        app = AppTest.from_file("../dashboard/app.py", default_timeout=45).run()
        app.selectbox[0].select(day).run()
        self.assertEqual(app.metric[0].value, "23,109")
        app.selectbox[1].select("Centro").run()
        self.assertEqual(app.metric[0].value, "9,545")
        app.radio[1].set_value("Reviews").run()
        app.selectbox[2].select("Sol").run()
        app.selectbox[3].select("Private room").run()
        self.assertFalse(app.exception)
        self.assertGreater(int(app.metric[0].value.replace(",", "")), 0)
