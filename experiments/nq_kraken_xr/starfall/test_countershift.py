import hashlib
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
import countershift as cs


class Evidence(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.now = datetime(2026,12,30,tzinfo=timezone.utc)
        (self.root/"release").write_bytes(b"test")
        self.row = dict(id="test",
            telemetry=dict(observed=self.now.isoformat(), alert_seconds=5),
            identity=dict(owner="ops", scoped=True, expires="2027-01-01T00:00:00Z"),
            software=dict(file="release",sha256=hashlib.sha256(b"test").hexdigest(),provenance_reviewed=True),
            automation=dict(human_approval=True,external_dispatch=False),
            access=dict(admin_mfa=True,least_privilege=True,reviewed=self.now.isoformat()),
            continuity=dict(tested=self.now.isoformat(),restore_validated=True,recovery_minutes=3,target_minutes=5))
        self.policy = cs.read(cs.POLICY)

    def decision(self):
        return cs.evaluate({"services":[self.row]}, self.root, self.now, self.policy)["decision"]

    def test_valid(self):
        self.assertEqual(self.decision(),"PASS")

    def test_missing(self):
        for k,_ in cs.ACTIONS:
            original = self.row.pop(k)
            self.assertEqual(self.decision(),"HOLD")
            self.row[k] = original

    def test_gates(self):
        for k,field,value in [
            ("telemetry","observed","2026-12-29T23:54:59Z"),
            ("identity","expires",self.now.isoformat()),
            ("software","sha256","0"*64),
            ("automation","external_dispatch",True),
            ("access","admin_mfa",1),
            ("continuity","recovery_minutes",6),
            ("telemetry","observed","2027-01-01T00:00:00Z")]:
            original = self.row[k][field]
            self.row[k][field] = value
            self.assertEqual(self.decision(),"HOLD")
            self.row[k][field] = original

    def test_links(self):
        (self.root/"link").symlink_to(self.root/"release")
        self.row["software"]["file"]="link"
        self.assertEqual(self.decision(),"HOLD")

    def test_policy(self):
        self.policy["decision_contract"]["dispatch_external_action"]="enabled"
        with self.assertRaises(ValueError):
            self.decision()

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            cs.unique([("id",1),("id",2)])
