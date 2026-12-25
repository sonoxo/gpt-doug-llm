import importlib.util
import pathlib
import socket
import threading
import unittest
import urllib.error
import urllib.request
from unittest.mock import patch

p = pathlib.Path(__file__).with_name("launch.py")
spec = importlib.util.spec_from_file_location("launcher", p)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class LaunchTests(unittest.TestCase):
    def test_conflict_and_read_only_routes(self):
        with socket.socket() as occupied:
            occupied.bind(("127.0.0.1", 0))
            occupied.listen()
            port = occupied.getsockname()[1]
            with m.create_server(port) as server:
                self.assertNotEqual(server.server_port, port)
                thread = threading.Thread(target=server.serve_forever, daemon=True)
                thread.start()
                root = f"http://127.0.0.1:{server.server_port}"
                try:
                    self.assertIn(b"xunia-local-bridge", urllib.request.urlopen(root).read())
                    for name in ["training.js", "cosmos.js", "global.js", "ontology.js", "world.html"]:
                        self.assertGreater(len(urllib.request.urlopen(root + "/" + name).read()), 100)
                    with patch.object(m, "fetch", return_value=b'{"events":[]}'):
                        self.assertEqual(urllib.request.urlopen(root + "/api/events").read(), b'{"events":[]}')
                    requests = [
                        urllib.request.Request(root + "/../launch.py"),
                        urllib.request.Request(root + "/", headers={"Host": "evil.invalid"}),
                        urllib.request.Request(root + "/", headers={"Origin": "https://evil.invalid"}),
                    ]
                    for req in requests:
                        with self.assertRaises(urllib.error.HTTPError):
                            urllib.request.urlopen(req)
                finally:
                    server.shutdown()
                    thread.join()

    def test_lan_requires_tls_and_no_arbitrary_proxy(self):
        with self.assertRaises(ValueError):
            m.create_server(0, "0.0.0.0")
        with self.assertRaises(ValueError):
            m.resolve("/api/events?url=https://example.com")


if __name__ == "__main__":
    unittest.main()
