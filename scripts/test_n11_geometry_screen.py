import unittest
import numpy as np
from scripts.n11_geometry_screen import segment_box


class Tests(unittest.TestCase):
    def hit(self,a,b,**kw):return segment_box(a,b,kw.pop('center',[0,0,0]),kw.pop('rotation',np.eye(3)),[1,1,1],**kw)
    def test_crossing_and_inside(self):
        r=self.hit([-2,0,0],[2,0,0]);self.assertEqual(r['enter_fraction'],.25);self.assertEqual(r['length_inside_m'],2.);self.assertTrue(r['interior'])
        self.assertTrue(self.hit([0,0,0],[.5,0,0])['interior'])
    def test_parallel_missing_and_face_touch(self):
        self.assertIsNone(self.hit([-2,2,0],[2,2,0]));self.assertTrue(self.hit([-2,1,0],[2,1,0])['touch_only'])
        self.assertTrue(self.hit([1,0,0],[2,0,0])['touch_only'])
    def test_rigid_transform_and_reversal(self):
        R=np.array([[0,-1,0],[1,0,0],[0,0,1]]);shift=np.array([3,-2,4]);a=np.array([-2.,.2,0]);b=np.array([2.,.2,0])
        self.assertEqual(self.hit(a,b),self.hit(shift+R@a,shift+R@b,center=shift,rotation=R))
        self.assertEqual(self.hit(a,b),self.hit(b,a))
    def test_inflation_and_invalid(self):
        self.assertIsNone(self.hit([-2,1.1,0],[2,1.1,0]));self.assertTrue(self.hit([-2,1.1,0],[2,1.1,0],inflation=.2)['interior'])
        for kw in (dict(inflation=-1),dict(rotation=np.zeros((3,3))),dict(center=[0,float('nan'),0])):
            with self.assertRaises(ValueError):self.hit([0,0,0],[1,1,1],**kw)
