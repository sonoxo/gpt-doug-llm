import io
import json
import threading
import unittest
from urllib.request import urlopen
from urllib.error import HTTPError
from unittest.mock import patch
try:
    import skyline as s
    from PIL import Image
except ImportError:
    s = None


@unittest.skipUnless(s, "Atlas dependencies required")
class BrowserTest(unittest.TestCase):
    def test_local(self):
        with s.ThreadingHTTPServer(("127.0.0.1",0),s.Handler) as server, patch.object(s,"CITIES",[("Richmond",(37.54,-77.44))]):
            root = f"http://127.0.0.1:{server.server_port}"
            threading.Thread(target=server.serve_forever,daemon=True).start()
            try:
                with self.assertRaises(HTTPError):
                    urlopen(root+"/skyline.py")
                self.assertIn(b"skyline.js",urlopen(root+s.ROOT).read())
                self.assertEqual(json.load(urlopen(root+s.ROOT+"cities?q=rich")),[[0,"Richmond"]])
                with self.assertRaises(HTTPError):
                    urlopen(root+s.ROOT+"map?id=88")
            finally:
                server.shutdown()

    def test_map(self):
        png = io.BytesIO()
        Image.new("RGB",(256,256),"red").save(png,"PNG")
        with patch("earth_atlas.request",return_value=png.getvalue()), patch.object(s,"osm",return_value=([],[])), patch.object(s,"ready",0), patch.object(s,"CITIES",[("Richmond",(37.54,-77.44))]):
            result = s.district(0)
            self.assertEqual(result["source"],"USGS")
            self.assertEqual(len(result["photos"]),2)
            self.assertGreater(result["photos"][0]["size"],result["photos"][1]["size"])
            self.assertIn("error",s.district(0))
