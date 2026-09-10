from dataclasses import replace
import unittest
import numpy as np
from . import r11_material_contact as j
from . import r11_fixed_contact_fixture as fixture


class MaterialContactTests(unittest.TestCase):
    def state(self,speed):
        m=j.material.Model(cells=9,ea=100.,density=.1)
        s=fixture.initial(4);p=np.asarray(s.positions);v=np.asarray(s.velocities)
        y=np.concatenate((p[0],np.zeros(3),[s.b,speed],p[1:].ravel(),v[1:].ravel(),[0.,0.]))
        return m,y

    def test_added_power_identity_for_both_transport_directions_and_damping(self):
        for speed in (-.1,0.,.1):
            for damping in (0.,1.):
                m,y=self.state(speed);c=j.contact.Model(stiffness=1000.,damping=damping,order=4)
                d0,r0=j.material.evaluate(m,y);d,r=j.evaluate(m,c,y)
                h=1e-7
                # Subtract only the independently evaluated baseline discrepancy.
                # Whole-world acceptance must still measure that discrepancy.
                baseline=(j.material.evaluate(m,y+h*d0)[1]['accounted']-j.material.evaluate(m,y-h*d0)[1]['accounted'])/(2*h)
                added=(j.evaluate(m,c,y+h*d)[1]['accounted']-j.evaluate(m,c,y-h*d)[1]['accounted'])/(2*h)
                self.assertLess(abs(added-baseline),2e-7)
                p0=(j.material.evaluate(m,y+h*d0)[1]['momentum']-j.material.evaluate(m,y-h*d0)[1]['momentum'])/(2*h)
                p1=(j.evaluate(m,c,y+h*d)[1]['momentum']-j.evaluate(m,c,y-h*d)[1]['momentum'])/(2*h)
                np.testing.assert_allclose(p1,p0,atol=1e-8,rtol=0.)

    def test_no_contact_exact_derivative_parity(self):
        m=j.material.Model();y=j.material.initial(m,length=1.)
        d,r=j.evaluate(m,j.contact.Model(),y);base,b=j.material.evaluate(m,y)
        np.testing.assert_array_equal(d,base);self.assertEqual(r['accounted'],b['accounted'])

    def test_reel_contact_force_is_not_omitted(self):
        m,y=self.state(.1);c=j.contact.Model(stiffness=1000.,damping=0.)
        d,r=j.evaluate(m,c,y)
        self.assertNotEqual(r['contact_reel_force'],0.)
        self.assertGreater(r['contact_energy'],0.)

    def test_full_driver_backends_agree_with_contact(self):
        from . import r14_closed_material_drive as drive
        from simulation.src.odm_sim.r30_winding_inputs import reference
        mechanical,y=self.state(.1);c=j.contact.Model(stiffness=1000.,damping=1.)
        a=drive.Model(mechanical,drive.electrical.from_inputs(reference()),'reference',c)
        b=replace(a,numerical_backend='compiled')
        da,ra=drive.material(a,y);db,rb=drive.material(b,y)
        np.testing.assert_allclose(da,db,atol=1e-10,rtol=1e-10)
        self.assertAlmostEqual(ra['accounted'],rb['accounted'],places=10)
