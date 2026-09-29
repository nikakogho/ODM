import math,unittest
from scripts import n10_drive_loss as d


class Tests(unittest.TestCase):
    def test_all_torque_and_speed_signs_close_power(self):
        p=d.Parameters()
        for torque in (-100.,0.,100.):
            for gear in (-100.,-1e-7,0.,1e-7,100.):
                for traverse in (-400.,-1e-7,0.,1e-7,400.):
                    r=d.evaluate(p,torque,gear,traverse)
                    self.assertGreaterEqual(r['gear_heat_W'],0.);self.assertGreaterEqual(r['traverse_heat_W'],0.)
                    self.assertAlmostEqual(r['gear_torque_Nm']*gear+r['traverse_torque_Nm']*traverse+r['gear_heat_W']+r['traverse_heat_W'],0.,places=11)

    def test_isolated_gear_does_not_remove_traverse_loss(self):
        r=d.evaluate(d.Parameters(),0.,0.,400.)
        self.assertEqual(r['gear_heat_W'],0.);self.assertGreater(r['traverse_heat_W'],0.)
        stopped=d.evaluate(d.Parameters(),100.,0.,0.)
        self.assertEqual(stopped['gear_torque_Nm'],0.);self.assertEqual(stopped['traverse_torque_Nm'],0.)

    def test_zero_law_and_invalid_inputs(self):
        p=d.Parameters(0.,0.,0.,0.)
        self.assertTrue(all(x==0. for x in d.evaluate(p,100.,10.,100.).values()))
        for kwargs in ({'gear_load_fraction':.6},{'speed_scale_rad_s':0.},{'traverse_coulomb_Nm':-1.}):
            with self.assertRaises(ValueError):d.Parameters(**kwargs)
        for v in (math.inf,math.nan,True):
            with self.assertRaises(ValueError):d.evaluate(p,v,0.,0.)


if __name__=='__main__':unittest.main()
