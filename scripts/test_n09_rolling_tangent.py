import unittest
from dataclasses import replace
import numpy as np
from scripts import n09_rolling_tangent as tangent,n09_rolling_guide as rolling
from work.n09_route_development import rolling_probe as probe


class Tests(unittest.TestCase):
    def test_local_assembly_matches_full_port_derivative(self):
        _,m,e,s,fixed,_=probe.fixture(8);mm=m.mechanical
        # Also exercise a translating carrier, not only a fixed contact owner.
        fixed=tuple(i for i in fixed if i!=1);q=np.asarray(s.drive.q);v=np.random.default_rng(51).normal(0,.02,mm.size)
        v[list(fixed)]=0.;v[6]=0.;v[-1]=0.;v[mm.guide_index]=3.;s=replace(s,drive=replace(s.drive,v=tuple(v)))
        K,C=tangent.evaluate(m,e,s.drive,fixed)
        active=tangent.ports.Sticking(mm,q,v,clutch=True,brake=True,fixed=fixed).active
        referenceK=np.zeros_like(K);referenceC=np.zeros_like(C)
        h=1e-7
        for i in active:
            d=np.eye(mm.size)[i]*h
            referenceK[:,i]=(rolling.evaluate(mm,q+d,v,e.guide)[0]-rolling.evaluate(mm,q-d,v,e.guide)[0])/(2*h)
            referenceC[:,i]=(rolling.evaluate(mm,q,v+d,e.guide)[0]-rolling.evaluate(mm,q,v-d,e.guide)[0])/(2*h)
        ii=np.ix_(active,active)
        np.testing.assert_allclose(K[ii],referenceK[ii],rtol=2e-5,atol=.02)
        np.testing.assert_allclose(C[ii],referenceC[ii],rtol=2e-5,atol=1e-5)
        self.assertLess(np.linalg.norm(K[ii]-referenceK[ii])/np.linalg.norm(referenceK[ii]),1e-6)
        self.assertLessEqual(np.max(np.linalg.eigvalsh(.5*(C[ii]+C[ii].T))),1e-8)


if __name__=='__main__':unittest.main()
