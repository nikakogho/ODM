from dataclasses import replace
import unittest
import numpy as np
from . import variational_winding as w,variational_electrical as j
from simulation.src.odm_sim.r30_winding_inputs import reference


class ElectricalTests(unittest.TestCase):
    def model(self,articulated=False):
        m=w.Model(dry_mass=80. if articulated else 160.,lower_mass=80. if articulated else 0.,outlet=(0.,.2,.1))
        return j.Model(m,j.electrical.from_inputs(reference()))

    def test_actual_current_join_balances_energy_and_both_momenta(self):
        for articulated in (False,True):
            m=self.model(articulated);s=j.initial(m,mode='clutch',stretch=1.001);before=j.accounted(m,s)
            row=w.evaluate(m.mechanical,s.q,s.v)
            for _ in range(30):s=j.step(m,s,1e-5,request=-10.)
            self.assertNotEqual(s.circuit[0],0.);self.assertNotEqual(s.v[6],0.)
            self.assertLess(abs(j.accounted(m,s)-before),1e-7)
            after=w.evaluate(m.mechanical,s.q,s.v)
            for key in ('momentum','angular_momentum'):np.testing.assert_allclose(after[key],row[key],atol=1e-9)

    def test_static_brake_and_isolation_preserve_state_and_no_creep(self):
        m=self.model(True);s=j.initial(m,mode='both',stretch=1.001)
        for _ in range(10):s=j.step(m,s,1e-5,request=-10.,isolated=True)
        self.assertEqual(s.q[6],1.);self.assertEqual(s.v[6],0.)
        self.assertTrue(s.isolated)
        self.assertEqual(j.step(m,s,1e-5),j.step(m,replace(s),1e-5))
        self.assertTrue(j.step(m,s,1e-5).isolated)

    def test_duplicate_rotor_inertia_and_unqualified_static_mode_rejected(self):
        m=self.model()
        with self.assertRaises(ValueError):j.Model(replace(m.mechanical,motor_axial_inertia=.001),m.electrical)
        s=j.initial(m,mode='both',stretch=1.01)
        with self.assertRaises(ValueError):j.step(m,s,1e-5,brake_capacity=.001)


if __name__=='__main__':unittest.main()
