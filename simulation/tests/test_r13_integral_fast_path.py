import unittest
import numpy as np
from simulation.src.odm_sim import r13_storage_chain as m
from simulation.tests.test_r13_storage_chain import fixture


class IntegralFastPathTests(unittest.TestCase):
    def test_exact_real_and_complex_tangents(self):
        model,s=fixture(); model,s=m.refine_arc(model,s,4); rng=np.random.default_rng(131701)
        for _ in range(20):
            q=np.array(s.q); q[:12]+=rng.normal(size=12)*.003
            q=q.astype(complex)+1j*1e-25*rng.normal(size=len(q)); frame=m.spatial.rotation(q[9:12])
            for side,func in (('feed',m.feed_point),('active',m.active_point)):
                tangent=m.tangent_function(model,q,side,frame)
                for u in (0.,.11,.5,.83,1.):
                    np.testing.assert_array_equal(tangent(u),func(model,q,u,frame)[3])

    def test_full_mass_potential_and_derivatives_exact(self):
        model,s=fixture(); model,s=m.refine_arc(model,s,2); rng=np.random.default_rng(131702)
        for _ in range(8):
            q=np.array(s.q); q[:12]+=rng.normal(size=12)*.01
            for index in (-1,3,9,12,13,15,16,17):
                z=q.astype(complex)
                if index>=0: z[index]+=1j*1e-25
                fast=m.integrals(model,z); reference=m.integrals(model,z,fast=False)
                np.testing.assert_array_equal(fast[0],reference[0])
                self.assertEqual(fast[1],reference[1])


if __name__=='__main__': unittest.main()
