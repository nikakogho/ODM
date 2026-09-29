"""Frame conditioning must not change physical geometry, ports or energy."""
from dataclasses import replace
import unittest
import numpy as np
from scripts import n04_model as a,n09_direct_package as package,n09_equilibrium_frame as frame


class Tests(unittest.TestCase):
    def fixture(self):
        m,e,s,report=a.build(package.reference(8));q=np.asarray(s.drive.q).copy();q[3:6]+=[.02,-.03,.04]
        spring=a.e.Spring(a.e.Point('world',(-.2,8.2,.15)),a.e.Point('hook'),0.,1e5,100.)
        e=replace(e,base=replace(e.base,springs=(*e.base.springs,spring)))
        return m,e,q,report

    def test_world_endpoints_and_all_translations_move_once(self):
        m,e,q,_=self.fixture();old=q.copy();shift=np.array([.2,-.05,-.15]);new,env=frame.translate(m.mechanical,e,q,shift)
        np.testing.assert_array_equal(q,old)
        for start in [0,*range(7,7+3*m.mechanical.cells,3),m.mechanical.size-8]:np.testing.assert_allclose(new[start:start+3]-q[start:start+3],shift,atol=1e-15)
        np.testing.assert_array_equal(new[3:7],q[3:7]);self.assertEqual(e.guide,env.guide)
        np.testing.assert_allclose(env.base.springs[-1].a.position,np.array(e.base.springs[-1].a.position)+shift)
        self.assertEqual(env.base.springs[:-1],e.base.springs[:-1])
        restored,original=frame.translate(m.mechanical,env,new,-shift)
        np.testing.assert_allclose(restored,q,atol=2e-15);self.assertEqual(original,e)

    def test_force_heat_mass_and_relative_geometry_covariance(self):
        m,e,q,_=self.fixture();v=np.random.default_rng(90155).normal(0,.003,m.mechanical.size);v[6]=0.
        new,env=frame.translate(m.mechanical,e,q,[.2,-.05,-.15])
        F,H,U=e.evaluate(q,v);f,h,u=env.evaluate(new,v)
        np.testing.assert_allclose(f,F,atol=2e-7,rtol=1e-10)
        self.assertAlmostEqual(H,h,places=8);self.assertAlmostEqual(U,u,places=7)
        np.testing.assert_allclose(a.w.mass(m.mechanical,new),a.w.mass(m.mechanical,q),atol=1e-11,rtol=1e-11)

    def test_gravity_changes_only_energy_origin(self):
        m,e,q,report=self.fixture();shift=np.array([.2,-.05,-.15]);new,_=frame.translate(m.mechanical,e,q,shift)
        difference=a.w.potential(m.mechanical,new)-a.w.potential(m.mechanical,q)
        expected=-report['total_mass_kg']*np.asarray(m.mechanical.gravity)@shift
        self.assertAlmostEqual(difference,expected,places=7)

    def test_rejects_invalid_shift_and_unknown_environment(self):
        m,e,q,_=self.fixture()
        for shift in ([0,1],[0,np.nan,0]):
            with self.assertRaises(ValueError):frame.translate(m.mechanical,e,q,shift)
        with self.assertRaises(ValueError):frame.translate(m.mechanical,object(),q,[0,0,0])


if __name__=='__main__':unittest.main()
