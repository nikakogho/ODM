import unittest
import numpy as np
from . import variational_winding as w,variational_midpoint as midpoint


class MidpointTests(unittest.TestCase):
    def test_reversibility_without_dissipation(self):
        m=w.Model(outlet=(0.,.2,0.));q,v=w.initial(m,stretch=1.001)
        a,b,_=midpoint.step(m,q,v,1e-5);c,d,_=midpoint.step(m,a,-b,1e-5)
        np.testing.assert_allclose(c,q,atol=2e-11,rtol=0.)
        np.testing.assert_allclose(d,-v,atol=2e-10,rtol=0.)

    def test_stiff_short_response_matches_resolved_explicit(self):
        m=w.Model(ea=2500000.,outlet=(0.,.2,0.));q,v=w.initial(m,stretch=1+60/m.ea)
        a,b=q.copy(),v.copy();before=w.evaluate(m,q,v)['energy']
        for _ in range(400):a,b=w.step(m,a,b,5e-7)
        for _ in range(20):q,v,row=midpoint.step(m,q,v,1e-5)
        self.assertLess(np.max(abs(q-a)),1e-7)
        self.assertLess(np.max(abs(v-b)),1e-3)
        self.assertLess(abs(w.evaluate(m,q,v)['energy']-before),1e-6)

    def test_invalid_step_rejected(self):
        m=w.Model();q,v=w.initial(m)
        with self.assertRaises(ValueError):midpoint.step(m,q,v,0.)


if __name__=='__main__':unittest.main()
