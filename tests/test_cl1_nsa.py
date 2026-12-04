import copy
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from cl1_nsa import InventoryError, assess, demo, parse
from cl1_nsa.cli import main


class TestCL1NSA(unittest.TestCase):
    def test_demo_and_dependency(self):
        report = assess(demo())
        self.assertFalse(report["certified"])
        self.assertEqual(report["counts"], dict(target_match=2, migration=2, review=1, unknown=1))
        self.assertEqual(report["assets"][0]["id"], "demo-firmware")
        rows = {r["id"]: r for r in report["assets"]}
        self.assertEqual(rows["demo-storage"]["dependency_blockers"], ["demo-legacy-kem"])
        self.assertEqual(report, assess(demo()))

    def test_invalid_inputs(self):
        for raw in (b'{"version":1,"version":1}', b'[]', b'x' * (1024*1024+1)):
            with self.assertRaises(InventoryError):
                assess(parse(raw))
        for field, value in (("depends_on", ["missing"]), ("retention_years", True),
                             ("criticality", []), ("evidence", "verified")):
            obj = copy.deepcopy(demo())
            obj["assets"][0][field] = value
            with self.assertRaises(InventoryError):
                assess(obj)

    def test_cycle(self):
        obj = demo()
        obj["assets"][0]["depends_on"] = ["demo-storage"]
        with self.assertRaises(InventoryError):
            assess(obj)

    def test_strict(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "inventory.json"
            p.write_text(json.dumps(demo()))
            with redirect_stdout(StringIO()):
                self.assertEqual(main(["assess", str(p), "--strict"]), 1)
            obj = demo()
            obj["assets"] = [obj["assets"][3]]
            p.write_text(json.dumps(obj))
            with redirect_stdout(StringIO()):
                self.assertEqual(main(["assess", str(p), "--strict"]), 0)

    def test_wrong_purpose(self):
        obj = demo()
        obj["assets"][3]["algorithm"] = "AES-256"
        row = next(r for r in assess(obj)["assets"] if r["id"] == "demo-signature")
        self.assertEqual(row["state"], "review")


if __name__ == "__main__":
    unittest.main()
