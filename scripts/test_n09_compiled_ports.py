import unittest
from dataclasses import replace
import numpy as np
from experiments import variational_winding as w,variational_compiled as compiled,variational_environment as e
from scripts import variational_dissipation as diss


class Tests(unittest.TestCase):
    def test_immutable_parameter_cache_tracks_changed_model(self):
        m=w.Model(cells=4);a=compiled.parameters(m)
        self.assertIs(a,compiled.parameters(m))
        changed=compiled.parameters(replace(m,ea=m.ea*2))
        self.assertEqual(changed.ea,a.ea*2);self.assertNotEqual(changed,a)

    def test_combined_air_and_viscosity_matches_reference(self):
        for n in (2,8,16):
            m=w.Model(cells=n);q,v=w.initial(m,length=3.,stretch=1.01);v=np.random.default_rng(n).normal(0,.2,m.size)
            q[3:6]=(.02,-.01,.03);p=diss.Parameters(strain_viscosity=20.)
            actual=diss.evaluate(m,q,v,p);reference=diss.evaluate_reference(m,q,v,p)
            np.testing.assert_allclose(actual[0],reference[0],atol=1e-9,rtol=1e-10)
            np.testing.assert_allclose(actual[1:],reference[1:],atol=1e-9,rtol=1e-10)

    def test_integrated_spring_ports_match_retained_spring_formulas(self):
        m=w.Model(cells=8,person_mass=120.);q,v=w.initial(m);v=np.random.default_rng(7).normal(0,.1,m.size)
        springs=(e.Spring(e.Point('upper',(.1,.2,.3)),e.Point('person',(-.1,.2,0.)),.2,1000.,20.,'tension'),
            e.Spring(e.Point('world',(0.,2.,0.)),e.Point('hook'),0.,1000.,20.))
        env=e.Environment(m,springs);actual=env.evaluate(q,v);reference=[np.zeros(m.size),0.,0.]
        for spring in springs:
            f,h,u=spring.evaluate(m,q,v);reference[0]+=f;reference[1]+=h;reference[2]+=u
        np.testing.assert_allclose(actual[0],reference[0],atol=1e-10,rtol=1e-11)
        np.testing.assert_allclose(actual[1:],reference[1:],atol=1e-10,rtol=1e-11)


if __name__=='__main__':unittest.main()
