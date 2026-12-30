import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from park_city import MONEY, City, check_city
from park_life import PEOPLE, save_data
from park_world import World, world_frame


class CivilizationTest(unittest.TestCase):
    def test_long_market(self):
        city = City()
        city.enabled = False
        for shift in range(1200):
            city.shift()
            if shift%2==0:
                city.converse()
            if shift%40==0:
                check_city(city.state)
        check_city(city.state)
        self.assertGreater(city.state["bank"],100)
        for person in city.people:
            self.assertGreater(person["work"],100)
            self.assertGreater(person["sales"],100)
            self.assertGreater(person["buys"],100)
            self.assertGreater(person["talks"],0)
            self.assertTrue(person["voices"])
            self.assertEqual(person["skill"],5)
        self.assertFalse(city.trade(2,2))

    def test_controls(self):
        w = World()
        w.key("v",0)
        self.assertIn("CIVILIZATION","".join(world_frame(w,80,24,0)))
        w.key("d",0)
        w.key("w",0)
        w.key("w",0)
        self.assertEqual(w.city.state["wallet"],45)
        w.key("b",0)
        self.assertEqual(w.city.state["wallet"],41)
        self.assertEqual(w.city.people[1]["player"],3)
        w.key("c",0)
        self.assertEqual(w.radio.target,PEOPLE[1])
        w.chat_key("\x1b")
        self.assertTrue(w.city.visible)
        check_city(w.city.state)

    def test_two_speakers(self):
        w = World()
        w.city.enabled = True
        w.city.people[0]["notes"].append("private detail")
        replies = [("demo","Hello from my post"),("demo","Can I buy a chart?")]
        with patch("park_life.local_chat",side_effect=replies) as model:
            w.advance(18)
            for _ in range(200):
                w.city.advance(w)
                if not w.city.pending:
                    break
                time.sleep(.005)
            self.assertEqual(model.call_count,2)
            self.assertNotIn("private detail",str(model.call_args_list))
            self.assertIn("Hello from my post",str(model.call_args))
            self.assertIn("Can I buy a chart?",w.city.context(0))
        self.assertEqual(len(w.city.state["feed"]),2)
        self.assertEqual(sum(p["talks"] for p in w.city.people),2)
        check_city(w.city.state)

    def test_upgrade_and_restart(self):
        with tempfile.TemporaryDirectory() as tmp, patch("pathlib.Path.home",return_value=Path(tmp)):
            w = World()
            w.begin()
            path = w.save_path
            w.end()
            old = save_data(w)
            old.pop("city")
            old.pop("visitors")
            old.update(version=1,clock=10000,steps=[3,1,0,0])
            path.write_text(json.dumps(old))
            w = World()
            w.begin()
            self.assertEqual(w.game.online,1)
            w.city.enabled = False
            w.advance(20)
            w.key("1",0)
            for ch in "/remember My favorite ride is Comet\r":
                w.chat_key(ch)
            w.end()
            z = World()
            z.begin()
            self.assertEqual(z.city.state,w.city.state)
            self.assertEqual(z.city.state["tick"],1)
            self.assertIn("Comet",z.city.context(0,private=True))
            self.assertNotIn("Comet",z.city.context(0))
            z.key("1",0)
            for ch in "/forget\r":
                z.chat_key(ch)
            self.assertFalse(z.city.people[0]["notes"])
            z.end()
            data = json.loads(path.read_text())
            data["city"]["wallet"] = MONEY+42
            path.write_text(json.dumps(data))
            z = World()
            z.begin()
            self.assertIsNone(z.save_path)
            z.end()
            self.assertEqual(json.loads(path.read_text()),data)


class InfinityTest(unittest.TestCase):
    @patch.dict("os.environ", {"STARFALL_INFINITY":"1"})
    def test_grants(self):
        w = World()
        c = w.city
        s = c.state
        for buyer in (None, 1):
            for _ in range(25):
                c.people[0]["stock"] = 1
                self.assertTrue(c.trade(buyer,0))
                self.assertFalse(c.trade(buyer,0))
        self.assertEqual(s["wallet"],40)
        self.assertEqual(c.people[1]["coins"],30)
        self.assertEqual(c.people[0]["coins"],230)
        self.assertEqual(s["issued"],200)
        w.globe.mode = 0
        w.globe.key("b",w)
        self.assertEqual(s["issued"],210)
        self.assertEqual(s["wallet"],40)
        for _ in range(1200):
            c.shift()
        check_city(json.loads(json.dumps(s)))
        s["issued"] += 1
        with self.assertRaises(ValueError):
            check_city(s)

    @patch.dict("os.environ", {"STARFALL_INFINITY":"1"})
    def test_isolation(self):
        with tempfile.TemporaryDirectory() as home, patch.object(Path,"home",return_value=Path(home)):
            w = World()
            w.begin()
            try:
                w.checkpoint()
                self.assertEqual(w.save_path.name,"infinity.json")
                self.assertTrue(w.save_path.exists())
                self.assertFalse(w.save_path.with_name("world.json").exists())
            finally:
                w.lock.close()


if __name__=="__main__":
    unittest.main()
