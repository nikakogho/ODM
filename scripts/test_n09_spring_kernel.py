import unittest
import numpy as np
from scripts import n09_spring_kernel as fast
from experiments import variational_winding as w,variational_environment as e


class Tests(unittest.TestCase):
    def test_seeded_full_attachment_and_mode_parity(self):
        for cells in (2,8,32):
            m=w.Model(cells=cells,lower_mass=20.,person_mass=60.,outlet=(.1,.2,.1));q,v=w.initial(m)
            rng=np.random.default_rng(cells);q[3:6]=(.2,-.1,.05);v=rng.normal(0,.2,m.size)
            bodies=('upper','person','world','hook')
            springs=[]
            for i,body in enumerate(bodies):
                a=e.Point(body,(.1,.2,-.1) if body!='hook' else (0.,0.,0.));b=e.Point('world',(1.,2.,3.))
                springs.append(e.Spring(a,b,.3,300.,5.,('both','tension','compression')[i%3]))
            springs=tuple(springs);actual=fast.evaluate(m,q,v,springs);expected=[np.zeros(m.size),0.,0.]
            for spring in springs:
                f,h,u=spring.evaluate(m,q,v);expected[0]+=f;expected[1]+=h;expected[2]+=u
            np.testing.assert_allclose(actual[0],expected[0],atol=1e-10,rtol=1e-12)
            np.testing.assert_allclose(actual[1:],expected[1:],atol=1e-10,rtol=1e-12)

    def test_zero_rest_and_clipped_unloading_parity(self):
        m=w.Model();q,v=w.initial(m);v[7:10]=(-100.,0.,0.)
        for mode,rest in (('both',0.),('tension',.2),('compression',2.)):
            s=e.Spring(e.Point('upper'),e.Point('hook'),rest,100.,200.,mode)
            a=fast.evaluate(m,q,v,(s,));b=s.evaluate(m,q,v)
            np.testing.assert_allclose(a[0],b[0],atol=1e-10);np.testing.assert_allclose(a[1:],b[1:],atol=1e-10)
            self.assertGreaterEqual(a[1],0.)

    def test_empty_and_singular_ports(self):
        m=w.Model();q,v=w.initial(m);f,h,u=fast.evaluate(m,q,v,())
        np.testing.assert_array_equal(f,0.);self.assertEqual((h,u),(0.,0.))
        s=e.Spring(e.Point('upper'),e.Point('upper'),1.,100.)
        with self.assertRaises(ValueError):fast.evaluate(m,q,v,(s,))

    def test_lower_body_fallback_preserves_reference(self):
        m=w.Model(lower_mass=20.);q,v=w.initial(m);v=np.random.default_rng(3).normal(size=m.size)
        s=e.Spring(e.Point('lower',(.1,.2,.3)),e.Point('hook'),.2,100.,10.)
        actual=fast.evaluate(m,q,v,(s,));expected=s.evaluate(m,q,v)
        np.testing.assert_array_equal(actual[0],expected[0]);np.testing.assert_array_equal(actual[1:],expected[1:])


if __name__=='__main__':unittest.main()
