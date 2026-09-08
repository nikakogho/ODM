import unittest
import numpy as np
from simulation.src.odm_sim import r13_compiled_hermite as fast
from simulation.src.odm_sim import r13_hermite_span as reference
from simulation.src.odm_sim import r13_storage_chain as chain
from simulation.tests.test_r13_storage_chain import fixture


class CompiledHermiteTests(unittest.TestCase):
    def test_mass_potential_and_complex_derivative_reference(self):
        model,state=fixture(); rng=np.random.default_rng(139001)
        for cells in (1,2,4,8):
            current,s=chain.refine_spans(model,state,cells) if cells>1 else (model,state)
            q=np.array(s.q); velocity=rng.normal(size=len(q))*.01
            for side in ('feed','active'):
                for index in (None,3,12,len(q)-1):
                    z=q.copy() if index is None else q.astype(complex)
                    if index is not None: z[index]+=1e-25j
                    data=chain.span_data(current,z,side)
                    for v in (None,velocity):
                        a=reference.integrals(*data,.2,100.,(0.,-9.81,0.),8,v)
                        b=fast.integrals(*data,.2,100.,(0.,-9.81,0.),8,v)
                        for x,y in zip(a,b):
                            np.testing.assert_allclose(x,y,rtol=1e-11,atol=1e-11)
                            if index is not None: np.testing.assert_allclose(np.imag(x)/1e-25,np.imag(y)/1e-25,rtol=1e-9,atol=1e-9)

    def test_taut_slack_partition_and_invalid_arguments(self):
        rng=np.random.default_rng(139002)
        for _ in range(100):
            q=rng.normal(size=14); q[-2:]=(0.,2.)
            data=reference.nodal_data(q,1,12,13)
            a=reference.integrals(*data,.2,100.,order=16)
            b=fast.integrals(*data,.2,100.,order=16)
            for x,y in zip(a,b): np.testing.assert_allclose(x,y,rtol=1e-10,atol=1e-10)
            z=q.astype(complex); z[5]+=1e-25j; perturbed=reference.nodal_data(z,1,12,13)
            a=reference.integrals(*perturbed,.2,100.,order=16)
            b=fast.integrals(*perturbed,.2,100.,order=16)
            for x,y in zip(a,b): np.testing.assert_allclose(np.imag(x)/1e-25,np.imag(y)/1e-25,rtol=1e-8,atol=1e-8)
        with self.assertRaises(fast.EnergyError): fast.integrals(*data,.2,100.,velocity=np.zeros(2))
        with self.assertRaises(fast.EnergyError): fast.integrals(*data,-.2,100.)

    def test_complex_velocity_is_not_silently_made_real(self):
        model,state=fixture(); data=chain.span_data(model,np.array(state.q),'feed')
        v=np.ones(len(state.q),dtype=complex); v[3]+=1e-20j
        a=reference.integrals(*data,.2,100.,velocity=v)
        b=fast.integrals(*data,.2,100.,velocity=v)
        self.assertNotEqual(np.imag(b[0]),0.)
        self.assertAlmostEqual(np.imag(a[0])/1e-20,np.imag(b[0])/1e-20,places=12)


if __name__=='__main__': unittest.main()
