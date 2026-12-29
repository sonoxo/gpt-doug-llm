import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from park_city import check_city
from park_globe import PORTS, course, land, move, weather
from park_life import restore, save_data, store_progress
from park_world import World, free, world_frame


class Earth(unittest.TestCase):
    def test_geo(self):
        self.assertTrue(land(40,-100))
        self.assertFalse(land(0,-150))
        for p in [(0,179.99),(89.99,55),(-89.99,-45)]:
            for angle in [0,1.57,3.14]:
                end = move(p,angle,50000)
                self.assertAlmostEqual(course(p,end)[0],50000,places=4)
                self.assertTrue(-180<=end[1]<180)

    def test_tour(self):
        g = World()
        g.key('g',0)
        for step in range(len(PORTS)):
            g.key('n',0)
            for _ in range(200):
                g.globe.advance(.1)
                if not g.globe.auto:
                    break
            self.assertEqual(g.globe.mode,1)
            self.assertEqual(g.globe.pos,PORTS[(step+1)%len(PORTS)][1:])
            g.key('f',0)
            self.assertEqual(g.globe.jobs,step+1)
            check_city(g.city.state)
        self.assertEqual(g.globe.visited,2**len(PORTS)-1)
        g.key('y',0)
        g.key('f',0)
        g.key('f',0)
        self.assertEqual(g.globe.jobs,len(PORTS))
        g.key('g',0)
        self.assertFalse(g.globe.active)

    def test_home(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"test.json"
            g = World()
            for key in "gkfbbs":
                g.key(key,0)
            self.assertEqual(g.city.state["wallet"],30)
            store_progress(g,path)
            u = World()
            restore(u,path,free)
            u.key('h',0)
            self.assertEqual(u.globe.pos,PORTS[0][1:])
            u.city.state["tick"] += 6
            u.key("u",0)
            u.key("u",0)
            self.assertEqual(u.city.state["wallet"],36)
            check_city(u.city.state)
            data = save_data(u)
            data["globe"]["pos"] = [300,1]
            path.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                restore(World(),path,free)
            del data["globe"]
            path.write_text(json.dumps(data))
            restore(World(),path,free)

    def test_frames(self):
        g = World()
        for k in "gkk":
            g.key(k,0)
            for w,h in [(56,19),(80,24),(200,70),(56,100)]:
                rows = world_frame(g,w,h,1,False)
                self.assertTrue(all(len(line)<w for line in rows))
                self.assertLess(len(rows),h)
                self.assertIn("EARTH",rows[0])
                self.assertIn("▀","".join(world_frame(g,w,h,1)))
        g.key('c',0)
        self.assertEqual(g.radio.target,"SKYDIVE")

    @patch("park_globe.HTTPSConnection")
    def test_weather(self,http):
        res = http.return_value.getresponse.return_value
        res.status = 200
        res.read.return_value = b'{"current":{"weather_code":73,"temperature_2m":-3,"is_day":1}}'
        self.assertEqual(weather((10,20)),("Snow",True,"-3C"))
        res.status = 503
        with self.assertRaises(ValueError):
            weather((10,20))


if __name__=="__main__":
    unittest.main()
