import unittest
import numpy as np
from scripts import n09_direct_exit_route as d,n09_single_layer_route as s


class Tests(unittest.TestCase):
    def test_full_useful_inventory_fits_one_straight_rail_and_fixed_axis(self):
        route=s.Route();rows=[d.geometry(route,x,tension=1630.) for x in np.linspace(.6,16.,101)]
        centers=np.array([r['guide_center'] for r in rows]);axes=np.array([r['guide_axis'] for r in rows])
        self.assertLess(np.ptp(centers[:,0]),1e-12);self.assertLess(np.ptp(centers[:,2]),1e-12)
        np.testing.assert_allclose(axes,np.tile(axes[0],(len(axes),1)),atol=1e-12)
        for row in rows:
            self.assertAlmostEqual(row['wound_m']+row['internal_m']+row['free_span_m'],route.total_rope,places=12)
            self.assertAlmostEqual(row['drive_torque_Nm'],1630.*row['vertical_effective_radius_m'],places=10)
            radial=np.array(row['pickup']);radial[1]=0.
            np.testing.assert_allclose(row['takeoff_shift_per_paid_length']+row['incoming_direction'],
                np.cross(row['rotation_axis'],radial)/route.helix_radius,atol=1e-12)
        self.assertLess(np.ptp(centers[:,1]),route.width)

    def test_actual_hook_kinematics_matches_drive_work(self):
        route=s.Route();delta=1e-5
        for span in np.linspace(.7,15.9,25):
            row=d.geometry(route,span,tension=1630.);lo=d.geometry(route,span-delta);hi=d.geometry(route,span+delta)
            # Fixed world anchor -> carrier motion is minus local hook motion.
            dh=(hi['hook_position']-lo['hook_position'])/(2*delta)
            self.assertAlmostEqual(row['drive_torque_Nm'],1630.*route.helix_radius*dh[1],places=7)
            self.assertLess(np.linalg.norm(dh[[0,2]]),1e-10)

    def test_capacity_and_span_reject(self):
        with self.assertRaises(ValueError):d.geometry(s.Route(),19.9)
        with self.assertRaises(ValueError):d.geometry(s.Route(),0.)


if __name__=='__main__':unittest.main()
