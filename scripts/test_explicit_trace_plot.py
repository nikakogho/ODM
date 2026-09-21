import unittest
import numpy as np
from scripts.plot_explicit_receiver_trace import orientation_change


class Tests(unittest.TestCase):
    def test_exact_axis_rotation_and_identity(self):
        for axis in np.eye(3):
            self.assertAlmostEqual(orientation_change(np.zeros(3),.1*axis),np.degrees(.1),places=12)
            self.assertLess(orientation_change(.1*axis,.1*axis),1e-12)

    def test_relative_same_axis_and_small_angle(self):
        self.assertAlmostEqual(orientation_change([.2,0,0],[.3,0,0]),np.degrees(.1),places=12)
        self.assertAlmostEqual(orientation_change([0,0,0],[1e-9,0,0]),np.degrees(1e-9),places=16)


if __name__=='__main__':unittest.main()
