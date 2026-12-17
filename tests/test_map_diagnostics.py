import unittest
from robotcrashlab.map_diagnostics import evaluate,cell_at
class MapTests(unittest.TestCase):
    def test_wall_disconnects(self):
        g=[[254,0,254] for _ in range(3)]
        self.assertFalse(evaluate(g,.1,(0,1),(2,1),0)["connected"])
    def test_narrow_gap(self):
        g=[[254]*7 for _ in range(5)]
        for y in (0,1,3,4):g[y][3]=0
        self.assertTrue(evaluate(g,.1,(1,2),(5,2),0)["connected"])
        self.assertFalse(evaluate(g,.1,(1,2),(5,2),.11)["connected"])
    def test_unknown_not_traversable(self):
        self.assertFalse(evaluate([[254,205,254]],.1,(0,0),(2,0),0)["connected"])
    def test_free_grid(self):
        self.assertTrue(evaluate([[254]*5 for _ in range(5)],.1,(0,0),(4,4),.23)["connected"])
    def test_floor_for_negative_coordinate(self):
        self.assertEqual(cell_at((-.01,.01),{"resolution":.05,"origin":[0,0]}),(-1,0))
