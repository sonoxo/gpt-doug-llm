import json
import tempfile
import threading
import time
import unittest
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest.mock import patch

from park_life import PEOPLE
from park_world import World, world_frame


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def respond(self, data):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def do_GET(self):
        self.respond({"models":[{"name":"qwen2.5:1.5b"}]})

    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.records.append((self.path,data))
        self.respond({"message":{"content":"Greetings!\033[2J"}})


class ParkLife(unittest.TestCase):
    def test_conversations(self):
        with HTTPServer(("127.0.0.1",0), Handler) as server:
            server.records = []
            th = threading.Thread(target=server.serve_forever,daemon=True)
            th.start()
            try:
                def connect(host,port,timeout):
                    return HTTPConnection(host,server.server_port,timeout=timeout)
                with patch("park_life.HTTPConnection",connect), patch.dict("os.environ",STARFALL_MODEL=""):
                    w = World()
                    w.key("1",0)
                    for i,name in enumerate(PEOPLE):
                        self.assertEqual(w.radio.target,name)
                        for k in "Hi Xbox!\r":
                            w.chat_key(k)
                        self.wait_reply(w)
                        path,data = server.records[i]
                        self.assertEqual(path,"/api/chat")
                        self.assertIn(name,data["messages"][0]["content"])
                        self.assertEqual(data["messages"][-1]["content"],"Hi Xbox!")
                        source,text = w.radio.log[name][-1]
                        self.assertEqual(source,"qwen2.5:1.5b")
                        self.assertNotIn("\033",text)
                        w.chat_key("\t")
                    w.chat_key("\x1b")
                    self.assertIsNone(w.radio.target)
            finally:
                server.shutdown()
                th.join()

    def wait_reply(self, w):
        for _ in range(200):
            w.radio.poll()
            if w.radio.pending is None:
                return
            time.sleep(.01)
        self.fail("Radio timed out")

    def test_visitors(self):
        w = World()
        for _ in range(300):
            w.advance(.2)
        self.assertTrue(all(n.visits for n in w.guests))
        n = w.guests[0]
        w.x,w.y = n.x,n.y
        w.key("c",0)
        self.assertEqual(w.radio.target,n.name)
        with patch("park_life.local_chat",side_effect=OSError):
            for k in "hello\n":
                w.chat_key(k)
            self.wait_reply(w)
        self.assertEqual(w.radio.log[n.name][-1][0],"offline")
        self.assertIn("offline","".join(world_frame(w,80,24,0)))

    def test_saves(self):
        with tempfile.TemporaryDirectory() as tmp, patch("pathlib.Path.home",return_value=Path(tmp)):
            w = World()
            w.begin()
            path = w.save_path
            w.x = 3
            w.game.steps = [3,4,1,0]
            w.ridden.add(6)
            w.radio.input = "private message"
            w.advance(16)
            self.assertNotIn("private",path.read_text())
            other = World()
            other.begin()
            self.assertIsNone(other.save_path)
            other.end()
            w.end()
            loaded = World()
            loaded.begin()
            self.assertEqual(loaded.x,3)
            self.assertEqual(loaded.game.steps,[3,4,1,0])
            self.assertEqual(loaded.ridden,{6})
            loaded.key("r",1)
            self.assertEqual(loaded.game.online,2)
            loaded.key("r",2)
            self.assertEqual(loaded.game.online,0)
            loaded.end()
            path.write_text("broken")
            w = World()
            w.begin()
            w.end()
            self.assertEqual(path.read_text(),"broken")


if __name__ == "__main__":
    unittest.main()
