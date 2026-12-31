import threading
import unittest
from unittest.mock import patch
from urllib.request import urlopen, Request
from urllib.error import HTTPError
import relief

class ReliefTests(unittest.TestCase):
    def test_richmond_orders(self):
        self.assertTrue(relief.endpoint('us/15/9335/12692').endswith('/15/12692/9335'))
        self.assertTrue(relief.endpoint('dem/12/1166/1586').endswith('/12/1166/1586.png'))
        self.assertIn('37.54000%2C-77.44000', relief.endpoint('osm/37.54000/-77.44000'))
    def test_fixed_providers(self):
        for bad in ['us/15/32768/3','earth/14/4/3','https://example.org','dem/12/-1/2','osm/90.00000/0.00000','../']:
            with self.assertRaises(ValueError):
                relief.endpoint(bad)
    def test_loopback(self):
        http,url=relief.server('const local=/*LOCAL_MAP*/false')
        threading.Thread(target=http.serve_forever,daemon=True).start()
        try:
            with urlopen(url) as r:
                self.assertEqual(r.read(),b'const local=true')
            with patch.object(relief,'images',return_value=('image/png',b'tile')):
                with urlopen(url+'map/dem/12/1166/1586') as r:
                    self.assertEqual(r.read(),b'tile')
            for header in [{'Host':'other.invalid'}, {'Sec-Fetch-Site':'cross-site'}]:
                with self.assertRaises(HTTPError) as err:
                    urlopen(Request(url,headers=header))
                self.assertEqual(err.exception.code,403)
        finally:
            http.shutdown()
            http.server_close()
