import unittest
from dataclasses import replace
import numpy as np
from scripts.n09_single_layer_route import Route


class Tests(unittest.TestCase):
    def test_inventory_inverse_and_no_reversal_in_declared_useful_range(self):
        r=Route();self.assertGreater(r.capacity,20.)
        previous=None
        for L in np.linspace(.6,16.,101):
            x=r.at_external(float(L));self.assertAlmostEqual(x['wound_m']+x['internal_m']+L,20.,places=12)
            self.assertAlmostEqual(r.from_wound(x['wound_m'])['external_m'],L,places=11)
            self.assertGreaterEqual(x['wound_m'],r.reserve)
            self.assertLess(abs(x['guide_m'][1]-r.tracking_offset),(r.width-r.rope_diameter)/2)
            if previous is not None:self.assertLess(x['winding_angle_rad'],previous)
            previous=x['winding_angle_rad']

    def test_virtual_work_includes_loaded_traverse_drive(self):
        r=Route()
        for L in (.6,4.,8.,12.,16.):
            x=r.at_external(L,1630.);eps=1e-5
            # Exact geometric work ratio against a separate inventory difference.
            hi=r.from_wound(x['wound_m']+eps);lo=r.from_wound(x['wound_m']-eps)
            slope=-(hi['external_m']-lo['external_m'])/(hi['winding_angle_rad']-lo['winding_angle_rad'])
            self.assertAlmostEqual(slope,x['effective_radius_m'],delta=2e-10)
            self.assertAlmostEqual(x['total_drive_torque_Nm'],1630*x['effective_radius_m'],places=11)
            hi=r.at_external(L+eps);lo=r.at_external(L-eps)
            traverse=(hi['guide_m'][1]-lo['guide_m'][1])/(2*eps)
            self.assertAlmostEqual(traverse,x['guide_axial_per_external_length'],delta=1e-10)

    def test_rope_helix_does_not_overlap_neighboring_turns(self):
        r=Route();theta=np.linspace(0,2*np.pi,101)
        p=np.c_[r.radius*np.cos(theta),r.start_axial+r.k*theta,r.radius*np.sin(theta)]
        q=np.c_[r.radius*np.cos(theta+2*np.pi),r.start_axial+r.k*(theta+2*np.pi),r.radius*np.sin(theta+2*np.pi)]
        np.testing.assert_allclose(np.linalg.norm(q-p,axis=1),r.pitch,atol=1e-14)
        self.assertGreater(r.pitch,r.rope_diameter)
        # This checks paired equal-azimuth neighbours only, not a CAD/contact seal.

    def test_impossible_inputs_and_inventory_reject(self):
        r=Route()
        for values in (dict(pitch=.004),dict(width=.005),dict(guide_radial=.02),dict(outlet_radial=.1)):
            with self.assertRaises(ValueError):replace(r,**values)
        for L in (0.,19.5,21.,float('nan')):
            with self.assertRaises(ValueError):r.at_external(L)


if __name__=='__main__':unittest.main()
