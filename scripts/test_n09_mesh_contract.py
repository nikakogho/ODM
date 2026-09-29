import unittest
import numpy as np
from scripts import n09_mesh_contract as m


class Tests(unittest.TestCase):
    def test_uniform_recovers_existing_transport_exactly(self):
        p=m.uniform(8)
        for i in range(8):
            for z in (0.,.25,1.):
                e=p.element(8.,i,z);self.assertEqual(e['reference_length_m'],1.)
                self.assertEqual(e['transport_coefficient'],1-(i+z)/8)

    def test_local_cells_stay_fine_without_thousands_of_global_nodes(self):
        p=m.outlet_refined()
        for length in (.21,8.,16.,19.99):
            h=np.diff(p.knots(length));np.testing.assert_allclose(h[:16],.1/16,atol=1e-14)
            self.assertAlmostEqual(sum(h),length);self.assertEqual(p.element(length,0,.5)['transport_coefficient'],1.)

    def test_material_coordinate_chain_rule(self):
        p=m.outlet_refined();L=8.;i=20;z=.4;rate=.7;e=p.element(L,i,z)
        # Material label measured from the fixed cable end is zeta-L.
        eps=1e-6;plus=p.element(L+eps*rate,i,z)['reference_position_m']-(L+eps*rate)
        minus=p.element(L-eps*rate,i,z)['reference_position_m']-(L-eps*rate)
        self.assertAlmostEqual((plus-minus)/(2*eps),-e['transport_coefficient']*rate,delta=1e-9)
        hplus=p.element(L+eps,i,z)['reference_length_m'];hminus=p.element(L-eps,i,z)['reference_length_m']
        self.assertAlmostEqual((hplus-hminus)/(2*eps),e['length_derivative'],delta=1e-9)

    def test_collapsed_folded_out_of_domain_rejected(self):
        with self.assertRaises(ValueError):m.outlet_refined(local_length=.3,minimum=.21)
        with self.assertRaises(ValueError):m.Partition((0.,0.,0.),(0.,1.1,1.),1.,20.)
        with self.assertRaises(ValueError):m.uniform(8).knots(.05)


if __name__=='__main__':unittest.main()
