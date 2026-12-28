import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts import nq_ops


class OpsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.env = patch.dict(os.environ, {
            "GPT_DOUG_AI_STOP_DIR": self.temp.name,
            "GPT_DOUG_AI_BLOCK_ALL": "0",
        })
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_render_sizes_and_modes(self):
        op = nq_ops.Ops()
        for map_mode in (False, True):
            op.map_mode = map_mode
            for w, h in ((30, 10), (72, 24), (86, 30), (120, 35), (180, 55)):
                with self.subTest(w=w, h=h, mode=map_mode):
                    lines = nq_ops.render(op, w, h).plain().split("\n")
                    self.assertEqual(len(lines), h)
                    self.assertTrue(all(len(line) <= w for line in lines))
                    self.assertIn("XUNIA", lines[0])
                    self.assertIn("QUIT", "\n".join(lines).upper())
                    if w >= 86 and h >= 30:
                        self.assertIn("SPATIAL LATTICE" if map_mode else "LOGICAL TOPOLOGY", "\n".join(lines))
                        self.assertIn("RSI VALIDATION", "\n".join(lines))

    def test_route_and_journal(self):
        op = nq_ops.Ops()
        self.assertIsNotNone(op.packet)
        op.classify("unknown violet piano ocean")
        self.assertEqual(op.packet["route"], "unknown")
        self.assertNotIn(op.source, str(op.events))
        for i in range(20):
            op.next(1)
        self.assertLessEqual(len(op.events), 8)

    def test_stop_latch(self):
        op = nq_ops.Ops()
        with patch.dict(os.environ, {"GPT_DOUG_AI_BLOCK_ALL": "1"}):
            op.refresh()
            self.assertIsNone(op.packet)
            self.assertIn("STOP LATCH ENGAGED", nq_ops.render(op, 120, 35).plain())

    def test_launch_from_other_directory(self):
        script = Path(nq_ops.__file__).resolve()
        result = subprocess.run([sys.executable, str(script), "--preview", "--map"], cwd=self.temp.name, capture_output=True, text=True, check=True)
        self.assertIn("SYNTHETIC SPATIAL LATTICE", result.stdout)
        self.assertIn("RSI VALIDATION", result.stdout)


if __name__ == "__main__":
    unittest.main()
