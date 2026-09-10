from dataclasses import replace
import unittest
import numpy as np
from . import r14_closed_material_drive as j
from simulation.src.odm_sim.r30_winding_inputs import reference


class ClosedMaterialDriveTests(unittest.TestCase):
    def model(self):return j.Model(j.mechanical.Model(),j.electrical.from_inputs(reference()))

    def test_open_clutch_is_exact_identity(self):
        m=self.model();y=np.asarray(j.initial(m).mechanical);r=j.mobility(m,y)['radius']
        candidates=np.random.default_rng(394).uniform(-100,100,1000)
        u=next(float(v) for v in candidates if r*(v/r)!=v)
        y[7]=u
        z,w,q,linked=j.clutch(m,y,17.123,0.,.001)
        np.testing.assert_array_equal(z,y)
        self.assertEqual((w,q,linked),(17.123,0.,False))

    def test_direct_mobility_matches_full_material_in_seeded_geometries(self):
        rng=np.random.default_rng(715)
        for backend in ('reference','compiled'):
            m=replace(self.model(),numerical_backend=backend)
            for _ in range(30):
                y=np.asarray(j.initial(m,length=float(rng.uniform(.2,20))).mechanical)
                y[8:11]+=rng.normal(0,.03,3)
                a=j.mobility(m,y);b=j.material(m,y)[1]
                for key in ('radius','radius_derivative','response'):
                    np.testing.assert_allclose(a[key],b[key],rtol=2e-14,atol=1e-14)

    def test_friction_impulse_preserves_linear_momentum_and_accounts_heat(self):
        m=self.model();s=j.initial(m,stretch=1.01,speed=.1);s=replace(s,gear_omega=-10.)
        e=j.accounted(m,s);p=j.mechanical.evaluate(m.mechanical,np.asarray(s.mechanical))[1]['momentum']
        y,w,q,_=j.clutch(m,np.asarray(s.mechanical),s.gear_omega,10.,.001)
        result=replace(s,mechanical=tuple(y),gear_omega=w,clutch_heat=q)
        self.assertGreater(q,0.);self.assertAlmostEqual(j.accounted(m,result),e,places=8)
        np.testing.assert_allclose(j.mechanical.evaluate(m.mechanical,y)[1]['momentum'],p,atol=1e-12,rtol=0.)

    def test_open_clutch_current_does_not_drive_rope(self):
        m=self.model();a=j.initial(m);b=a
        for _ in range(100):
            a=j.step(m,a,1e-5,request=-100.);b=j.step(m,b,1e-5,request=0.)
        self.assertEqual(a.mechanical,b.mechanical)
        self.assertNotEqual(a.electrical[0],b.electrical[0]);self.assertNotEqual(a.gear_omega,b.gear_omega)

    def test_closed_common_stage_energy_and_momentum(self):
        m=self.model();s=j.initial(m,stretch=1.01);e=j.accounted(m,s)
        p=j.mechanical.evaluate(m.mechanical,np.asarray(s.mechanical))[1]['momentum']
        for _ in range(100):s=j.step(m,s,1e-5,capacity=10.,request=-10.)
        self.assertLess(abs(j.accounted(m,s)-e),1e-7)
        np.testing.assert_allclose(j.mechanical.evaluate(m.mechanical,np.asarray(s.mechanical))[1]['momentum'],p,atol=1e-10,rtol=0.)

    def test_static_loaded_constraint_has_no_artificial_slip_creep(self):
        m=self.model();s=j.initial(m,stretch=1.01);g=m.driver.gear;c=g.circuit
        radius=j.mechanical.evaluate(m.mechanical,np.asarray(s.mechanical))[1]['radius']
        force=-1.005;torque=force*radius;current=torque/(g.ratio*c.kt)
        s=replace(s,electrical=(current,0.,torque/g.mesh_stiffness,50.,50.)+(0.,)*8)
        old=s
        for _ in range(5000):s=j.step(m,s,.0001,capacity=10.,request=force,hook_force=(1.,0.,0.),body_force=(-1.,0.,0.))
        self.assertLess(abs(s.mechanical[6]-old.mechanical[6]),1e-11)
        self.assertLess(abs(s.mechanical[7]),1e-10);self.assertLess(s.clutch_heat,1e-14)


if __name__=='__main__':unittest.main()
