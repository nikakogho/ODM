import unittest
import numpy as np
from scripts.inspect_saved_shape import geometry


class ShapeTests(unittest.TestCase):
    def test_straight_and_bowed_polyline(self):
        self.assertEqual(geometry([[0,0,0],[1,0,0],[2,0,0]])['max_transverse_m'],0.)
        row=geometry([[0,0,0],[1,.2,0],[2,0,0]])
        self.assertAlmostEqual(row['max_transverse_m'],.2)
        self.assertGreater(row['polyline_m'],row['chord_m'])

    def test_rigid_transform_and_invalid(self):
        p=np.array([[0.,0.,0.],[1.,.2,0.],[2.,0.,0.]])
        rot=np.array([[0.,-1.,0.],[1.,0.,0.],[0.,0.,1.]])
        a=geometry(p);b=geometry(p@rot.T+[10.,20.,30.])
        for key in a:self.assertAlmostEqual(a[key],b[key],places=12)
        with self.assertRaises(ValueError):geometry([[0,0,0],[0,0,0]])


if __name__=='__main__':unittest.main()
