import io
import json
import unittest
from unittest.mock import patch

from park_world import World,world_frame
from park_globe import Globe,PORTS
from park_city import check_city
import earth_life
try:
    from PIL import Image
except ImportError:
    Image = None
if Image:
    from earth_atlas import Atlas, District, aerial, features, route, travel, scene, display


class Economy(unittest.TestCase):
    def test_catchup_and_validation(self):
        data = {}
        a = earth_life.update(data,(37,-77),1)
        b = earth_life.update(data,(38,-77),1)
        self.assertIsNot(a,b)
        earth_life.update(data,(37,-77),100000)
        earth_life.validate(data)
        self.assertEqual(b[0],1)
        self.assertEqual(a[0],100000)
        with self.assertRaises(ValueError):
            earth_life.validate({"x":[1,-1,2,3,4,0]})

    def test_legacy(self):
        g = Globe()
        old = json.loads(json.dumps(g.dump()))
        del old["settlements"]
        g.load(old)
        self.assertEqual(g.settlements,{})


@unittest.skipUnless(Image,"Pillow optional")
class Render(unittest.TestCase):
    def setUp(self):
        self.w = World()
        self.g = self.w.globe
        self.g.active = True
        self.g.mode = 1
        self.g.atlas = Atlas([(n,(a,b)) for n,a,b in PORTS])

    def test_search_and_profile(self):
        g = self.g
        g.atlas.entry = ""
        for key in "Tokyo\r":
            g.atlas.search(g,key)
        self.assertEqual(g.pos,PORTS[12][1:])
        g.mode = 0
        self.w.key("e",0)
        self.w.key("e",0)
        self.assertEqual(self.w.city.state["wallet"],43)
        check_city(self.w.city.state)
        restored = Globe()
        restored.load(json.loads(json.dumps(g.dump())))
        self.assertEqual(restored.settlements,g.settlements)
        g.pos = (0,-150)
        self.assertIsNone(g.atlas.district(g.pos))

    def test_geometry(self):
        def way(tags,path):
            return {"tags":tags,"id":101,"geometry":[dict(lat=y,lon=x) for x,y in path]}
        road = way({"highway":"primary"},[(0,0),(0,.002)])
        block = way({"building":"yes","building:levels":"4"},[(0,0),(.001,0),(.001,.001),(0,0)])
        roads,blocks = features((0,0),dict(elements=[road,block]))
        self.assertAlmostEqual(blocks[0][1],13.2)
        track = route(roads[0][0])
        self.assertAlmostEqual(travel(track,15)[1],15)
        self.assertAlmostEqual(travel(track,track[1][-1]*2-15)[1],15)
        zone = District((0,0),roads,blocks,None,True)
        self.g.pos = (0,0)
        for m in (1,0):
            self.g.mode = m
            for angle in (0,1,2,3,4,5):
                self.g.yaw = angle
                image = scene(zone,self.g,200,112,1,True,"Clear",20,1)
                self.assertEqual(image.size,(200,112))

    def test_mono(self):
        self.w.key("/",0)
        self.g.atlas.search(self.g,"T")
        rows = world_frame(self.w,80,25,0,False)
        self.assertIn("Tokyo","".join(rows))
        self.assertNotIn("\033","".join(rows))

    def test_frames(self):
        for terminal in ("Apple_Terminal","iTerm.app","other"):
            with patch.dict("os.environ",{"TERM_PROGRAM":terminal,"TMUX":""}):
                rows = world_frame(self.w,80,25,0)
                self.assertLess(len(rows),25)
                self.assertIn("1337;File" if terminal=="iTerm.app" else "▀",rows[1])

    @patch("earth_atlas.request")
    def test_tiles(self,fetch):
        tile = io.BytesIO()
        Image.new("RGB",(256,256),"red").save(tile,"JPEG")
        fetch.return_value = tile.getvalue()
        photo = aerial(self.g.pos)
        self.assertEqual(fetch.call_count,9)
        self.assertIsNone(aerial((51,0)))
        zone = District(self.g.pos,[],[],photo)
        image = scene(zone,self.g,300,200,0,True,"Clear",15,2)
        self.assertGreater(image.getpixel((150,150))[0],200)

    @patch("earth_atlas.request")
    def test_international_flight(self,fetch):
        tile = io.BytesIO()
        Image.new("RGB",(256,256),"green").save(tile,"JPEG")
        fetch.return_value = tile.getvalue()
        self.assertIsNone(aerial((86,0),13,True))
        photo = aerial((51,179.999),13,True)
        self.assertEqual(fetch.call_count,9)
        self.assertTrue(any(c.args[1].endswith("/0.jpg") for c in fetch.call_args_list))
        self.assertTrue(all(c.args[0]=="tiles.maps.eox.at" for c in fetch.call_args_list))
        self.assertEqual(photo[0].getpixel((0,0))[3],0)

    def test_photo_switch(self):
        photo = (Image.new("RGBA",(768,768),"red"),384,384,2)
        zone = District(self.g.pos,[],[([(-80,-80),(80,-80),(80,80),(-80,80),(-80,-80)],70)],photo)
        zone.far = (Image.new("RGBA",(768,768),"blue"),384,384,30)
        def frame():
            return scene(zone,self.g,480,280,1,True,"Clear",0,1)
        a = frame()
        self.assertGreater(a.getpixel((240,180))[0],220)
        self.assertGreater(a.getpixel((240,70))[2],a.getpixel((240,70))[0])
        self.w.key("z",0)
        self.assertFalse(self.g.photo_view)
        self.assertNotEqual(a.tobytes(),frame().tobytes())
