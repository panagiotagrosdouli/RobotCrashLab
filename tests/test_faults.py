import unittest
from robotcrashlab.faults import Fault, Mission, execute
from robotcrashlab.sweep import sweep

class TestFaults(unittest.TestCase):
    def test_schedule(self):
        f = Fault("sensor_dropout", 2, 3)
        self.assertEqual([f.active(t) for t in range(6)], [False,False,True,True,True,False])
    def test_invalid(self):
        with self.assertRaises(ValueError): Fault("unknown",0)
        with self.assertRaises(ValueError): Fault("block",0)
        with self.assertRaises(ValueError): Fault("sensor_dropout",0,0)
    def test_clean(self):
        m = Mission((5,3),(0,1),(4,1))
        self.assertEqual(execute(m,"abort"),execute(m,"recover"))
        self.assertEqual(execute(m,"recover")["steps"],4)
    def test_dropout(self):
        m = Mission((5,3),(0,1),(4,1),(Fault("sensor_dropout",1,2),))
        r = execute(m,"recover")
        self.assertTrue(r["success"])
        self.assertEqual(r["ticks"],6)
        self.assertEqual(len(r["events"]),2)
        self.assertFalse(execute(m,"abort")["success"])
    def test_stall(self):
        m = Mission((5,3),(0,1),(4,1),(Fault("actuator_stall",0,2),))
        r = execute(m,"recover")
        self.assertEqual(r["ticks"],6)
        self.assertEqual(r["steps"],4)
    def test_block(self):
        m = Mission((5,3),(0,1),(4,1),(Fault("block",1,cell=(2,1)),))
        r=execute(m,"recover")
        self.assertTrue(r["success"])
        self.assertNotIn((2,1),r["trace"])
        self.assertEqual(r["replans"],1)
    def test_persistent_fault(self):
        m=Mission((5,3),(0,1),(4,1),(Fault("sensor_dropout",0),),limit=10)
        r=execute(m,"recover")
        self.assertEqual(r["status"],"timeout")
        self.assertEqual(r["steps"],0)
    def test_reproducibility(self):
        self.assertEqual(sweep(7,10),sweep(7,10))
        self.assertEqual(len(sweep(7,10)["rows"]),10)
    def test_mission_bounds(self):
        with self.assertRaises(ValueError): Mission((2,2),(0,0),(2,0))
