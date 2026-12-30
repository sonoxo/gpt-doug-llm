import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import toolbox as t


class Sales(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.db = t.billing.connect(self.root/"test.db")
        self.addCleanup(self.db.close)

    def test_store(self):
        self.assertNotIn("mailto:", t.store())
        self.assertEqual(t.store("sales@example.org").count("mailto:"),5)
        with self.assertRaises(ValueError):
            t.store('a@example.org?cc=x')

    def test_pipeline(self):
        f = self.root/"leads.json"
        lead = dict(organization="Example", pain="sales workflow")
        f.write_text(json.dumps([lead,lead,dict(organization="Other",pain="unrelated")]))
        results = t.drafts(f,{"automation":500})
        self.assertEqual(len(results),2)
        rows = {x["prospect"]["organization"]:x for x in results}
        self.assertEqual(rows["Example"]["results"][2]["output"],"automation")
        self.assertFalse(rows["Other"]["results"][-1]["review_passed"])
        self.assertTrue(rows["Example"]["approval_required"])

    def test_receipts(self):
        with self.assertRaises(ValueError):
            t.order(self.db,"report","Example","Scope","1",False)
        ids = [t.order(self.db,"report","Example","Scope","12.34",True)["invoice_id"] for _ in range(2)]
        self.assertFalse(t.scorecard(self.db))
        t.billing.verify_receipt(self.db,ids[0],"TEST-001",True)
        with self.assertRaises(ValueError):
            t.billing.verify_receipt(self.db,ids[1],"TEST-001",True)
        self.assertEqual(t.scorecard(self.db),{"report":1234})

    def test_cli(self):
        def run(*args):
            with patch.object(Path,"home",return_value=self.root), patch.dict(os.environ,{"SONOXO_BILLING_DB":str(self.root/"test.db")}), patch.object(sys,"argv",["toolbox",*args]), contextlib.redirect_stdout(io.StringIO()):
                t.main()
        run("invoice","report","Example","1 file","49.99","--agreed-and-tag-verified")
        key = self.db.execute("SELECT invoice_id FROM invoices").fetchone()[0]
        f = self.root/"input.csv"
        f.write_text("date,product,amount\n2026-01-02,<script>,0.10\n2026-01-03,Other,0.20\n")
        with self.assertRaises(ValueError):
            run("deliver",key,str(f))
        with patch("getpass.getpass",return_value="TEST-002"):
            run("receipt",key,"--confirmed-in-cashapp")
        run("deliver",key,str(f))
        html = next(self.root.rglob("*-sales.html")).read_text()
        self.assertIn("$0.30",html)
        self.assertIn("&lt;script&gt;",html)
        self.assertNotIn("TEST-002",html)

    def test_bad_rows(self):
        f = self.root/"input.csv"
        for amount in ["1.234","1e5","NaN","-1","0"]:
            f.write_text("date,product,amount\n2026-01-02,Test,"+amount)
            with self.assertRaises(ValueError):
                t.report(f,"Client")
