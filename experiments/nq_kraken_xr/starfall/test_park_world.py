import unittest

from park_world import SITES, World, free, world_frame


class Tour(unittest.TestCase):
    def test_tour(self):
        g = World()
        for i in range(len(SITES)):
            if i:
                g.key("t",0)
            self.assertEqual(g.goal,i)
            g.key("n",0)
            for _ in range(600):
                if not g.path:
                    break
                g.advance(.08)
                self.assertTrue(free(g.x,g.y))
            self.assertLessEqual(g.distance(i),3.3)
            gate = g.x,g.y
            g.key("f",1)
            if i < 4:
                self.assertEqual(g.talk,i)
                for k in g.game.pattern.lower():
                    g.key(k,2)
                self.assertEqual(g.game.online,i+1)
            else:
                self.assertEqual(g.ride,i)
                self.assertNotEqual(g.camera(1)[:3],g.camera(3)[:3])
                for tick in range(32):
                    rows = world_frame(g,80,24,1+tick*.7)
                    self.assertLess(len(rows),24)
                g.key("w",3)
                self.assertEqual((g.x,g.y),gate)
            g.key("f",25)
            self.assertEqual((g.x,g.y),gate)
            self.assertIsNone(g.ride)
            self.assertIsNone(g.talk)
        self.assertEqual(g.ridden,{4,5,6})
        self.assertEqual(g.game.online,4)

    def test_movement(self):
        g = World()
        g.key("f",0)
        self.assertIsNone(g.talk)
        g.key("n",0)
        self.assertTrue(g.path)
        for _ in range(20):
            g.key("w",1)
        self.assertFalse(g.path)
        self.assertLess(g.y,-1)
        g.key("f",1)
        g.key("e",1)
        self.assertEqual(g.retries,1)
        for i in range(4):
            g.key(str(i+1),1)
            self.assertEqual(g.game.inspect,i)
        g.key("f",2)
        g.key("l",2)
        g.key("d",3)
        self.assertGreater(g.x,0)
        g.key("m",4)
        self.assertIn("@","".join(world_frame(g,60,20,4)))
        for _ in range(48):
            g.budget(.1)
        self.assertEqual(g.detail,0)
        for _ in range(48):
            g.budget(.01)
        self.assertEqual(g.detail,2)


if __name__ == "__main__":
    unittest.main()
