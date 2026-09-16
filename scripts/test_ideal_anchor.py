import unittest
from dataclasses import replace
import numpy as np
from scripts import carrier_cable_join as c,ale_port_checkpoint as checkpoint,cable_angular_audit as audit
from scripts.test_carrier_current_join import fixture
from scripts.test_ale_port_checkpoint import SETTINGS


class IdealAnchorTests(unittest.TestCase):
    def test_constraint_reaction_and_energy_momentum(self):
        body=c.carrier.Model(ea=100.,density=.2,dry_mass=40.,gravity=(0.,-9.81,0.))
        m=c.Model(body,fixed_hook=(.04,1.02,0.));y=c.initial(m,speed=0.,gradient=(0.,1.02,0.));y[9:15]=[.01,.02,-.01,.001,.002,.003]
        dy,row=c.evaluate(m,y);self.assertTrue(np.all(dy[18:24]==0.));eps=1e-6
        a=c.evaluate(m,y+eps*dy)[1];b=c.evaluate(m,y-eps*dy)[1]
        np.testing.assert_allclose((a['momentum']-b['momentum'])/(2*eps),row['total_mass']*np.array(body.gravity)+row['anchor_reaction'],atol=1e-7)
        self.assertAlmostEqual((a['energy']-b['energy'])/(2*eps)+row['numerical_energy_defect_rate'],0.,delta=2e-6)
        np.testing.assert_allclose((a['closure']-b['closure'])/(2*eps),0.,atol=1e-9)
        np.testing.assert_allclose((a['angular_momentum']-b['angular_momentum'])/(2*eps),audit.rate(m,y)['predicted_rate'],atol=1e-7)

    def test_invalid_anchor_geometry_and_motion_rejected(self):
        m=c.Model(c.carrier.Model(),fixed_hook=(1.,0.,0.))
        with self.assertRaises(ValueError):c.initial(m)
        with self.assertRaises(ValueError):replace(m,fixed_hook=(float('nan'),0.,0.))
        m=replace(m,fixed_hook=(1.06,0.,0.));y=c.initial(m,speed=0.)
        y[21]=.001
        with self.assertRaises(ValueError):c.evaluate(m,y)

    def test_anchor_is_part_of_checkpoint_model(self):
        m=fixture();m=replace(m,mechanical=replace(m.mechanical,fixed_hook=(1.06,0.,0.)))
        s=checkpoint.h.initial(m,speed=0.);doc=checkpoint.pack(m,s,settings=SETTINGS)
        restored=checkpoint.unpack(checkpoint.contract.canonical(doc))[0]
        self.assertEqual(restored,m)

    def test_implicit_solver_eliminates_fixed_anchor_coordinates(self):
        from scripts import carrier_locked_interval as interval
        m=fixture();m=replace(m,mechanical=replace(m.mechanical,fixed_hook=(1.06,0.,0.)))
        y=interval.current.initial(m,speed=0.)
        end,row=interval.advance(m,y,.00002,clutch=True,brake=True,method='Radau')
        np.testing.assert_array_equal(end[18:24],y[18:24]);self.assertLess(abs(row['energy_error']),2e-7)


if __name__=='__main__':unittest.main()
