import os
import pty
import select
import subprocess
import sys
import termios
import time
import unittest
from pathlib import Path

from terminal_park import Park, frame


class TerminalTest(unittest.TestCase):
    def test_game(self):
        p = Park()
        p.key("e", 0)
        self.assertEqual(p.trace[2], "Expected Q")
        p.key("q", 0)
        p.key("d", 0)
        p.key("a", 0)
        self.assertEqual(p.steps[0], 0)
        for n, pattern in enumerate(("QEE", "EQQE", "QEEQQ", "EQQEEQ")):
            self.assertEqual(p.pattern, pattern)
            for key in pattern.lower():
                p.key(key, 1)
            self.assertEqual(p.online, n+1)
            p.key("d", 2)
        self.assertEqual(p.online, 4)
        p.key("r", 3)
        self.assertEqual(p.online, 0)

    def test_layout(self):
        p = Park()
        for w,h in [(1,1),(30,10),(56,19),(80,24),(120,42),(200,70)]:
            rows = frame(p,w,h,3,False)
            self.assertLessEqual(len(rows), h)
            self.assertTrue(all(len(row)<w for row in rows))
        self.assertNotEqual(frame(p,80,24,0),frame(p,80,24,1))

    def test_tty(self):
        master, slave = pty.openpty()
        before = termios.tcgetattr(slave)
        proc = subprocess.Popen(["bash","kraken.sh","terminal"],cwd=Path(__file__).parent,
            stdin=slave,stdout=slave,stderr=slave,env=dict(os.environ,COLUMNS="88",LINES="26"))
        def read_until(expected):
            buf = b""
            deadline = time.monotonic()+5
            while expected not in buf and time.monotonic()<deadline:
                if select.select([master],[],[],.1)[0]:
                    buf += os.read(master,65536)
            self.assertIn(expected,buf)
        try:
            read_until(b"STARFALL PARK")
            os.write(master,b"4qee")
            read_until(b"PIP OK")
            os.write(master,b"deqqedqeeqqdeqqeeq")
            read_until(b"KRAKEN RELEASED")
            os.write(master,b"x")
            read_until(b"\033[?1049l")
            self.assertEqual(proc.wait(3),0)
            self.assertEqual(termios.tcgetattr(slave),before)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
            os.close(master)
            os.close(slave)


if __name__ == "__main__":
    unittest.main()
