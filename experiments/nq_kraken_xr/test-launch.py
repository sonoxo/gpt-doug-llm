import http.client
import importlib.util
import pathlib
import socket
import threading
import unittest
from unittest.mock import patch

p = pathlib.Path(__file__).with_name("launch.py")
spec = importlib.util.spec_from_file_location("launcher", p)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def get(port, path="/", headers=None):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        conn.request("GET", path, headers=headers or {})
        response = conn.getresponse()
        return response.status, response.read()
    finally:
        conn.close()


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
                actual = server.server_port
                try:
                    self.assertIn(b"xunia-local-bridge", get(actual)[1])
                    for name in ["training.js", "cosmos.js", "global.js", "ontology.js", "world.html", "studio.html", "studio.js", "environment.html", "environment.js"]:
                        status, body = get(actual, "/" + name)
                        self.assertEqual(status, 200)
                        self.assertGreater(len(body), 100)
                    with patch.object(m, "fetch", return_value=b'{"events":[]}'):
                        self.assertEqual(get(actual, "/api/events"), (200, b'{"events":[]}'))
                    self.assertEqual(get(actual, "/../launch.py")[0], 404)
                    self.assertEqual(get(actual, headers={"Host": "evil.invalid"})[0], 403)
                    self.assertEqual(get(actual, headers={"Origin": "https://evil.invalid"})[0], 403)
                finally:
                    server.shutdown()
                    thread.join()

    def test_non_loopback_requires_tls_and_no_arbitrary_proxy(self):
        with self.assertRaises(ValueError):
            m.create_server(0, "localhost")
        with self.assertRaises(ValueError):
            m.resolve("/api/events?url=https://example.com")


if __name__ == "__main__":
    unittest.main()
