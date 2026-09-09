import unittest
import numpy as np
from simulation.scripts.r13_equilibrated_load import prepare
from simulation.scripts import r13_penalty_jacobian_probe as g


class EquilibratedLoadTests(unittest.TestCase):
    def test_straight_string_analytical_extension_and_mass_ownership(self):
        rest=np.ones(3); x=np.column_stack((np.full(4,2.),np.zeros(4),np.arange(4)*1.01)); original=x.copy()
        for target in (5.,40.,100.):
            result,material,history=prepare(x,rest,target,ea=1000.)
            np.testing.assert_array_equal(material,rest); np.testing.assert_array_equal(x,original)
            np.testing.assert_array_equal(result[0],x[0])
            self.assertAlmostEqual(result[-1,2],3*(1+target/1000.),places=8)
            force=g.evaluate(result,material,1000.,1e9,.0325)[0]
            self.assertLess(np.max(abs(force[1:-1])),1e-7)
            self.assertAlmostEqual(np.linalg.norm(force[-1]),target,places=6)
            self.assertLess(abs(history[-1]['tail_reaction_N']-target),1e-6)

    def test_invalid_target_and_geometry_rejected(self):
        x=np.array([[2.,0.,0.],[2.,0.,1.],[2.,0.,2.]])
        for target in (0.,-1.,float('nan'),float('inf')):
            with self.assertRaises(ValueError): prepare(x,np.ones(2),target)
        with self.assertRaises(ValueError): prepare(x,np.zeros(2),40.)
        x[-1]=x[-2]
        with self.assertRaises(ValueError): prepare(x,np.ones(2),40.)

    def test_internal_tolerance_is_explicit_and_validated(self):
        rest=np.ones(3); x=np.column_stack((np.full(4,2.),np.zeros(4),np.arange(4)*1.01))
        fine,_,_=prepare(x,rest,40.,ea=1000.)
        coarse,_,_=prepare(x,rest,40.,ea=1000.,force_tolerance=1e-6)
        np.testing.assert_allclose(fine,coarse,atol=1e-10)
        for tolerance in (0.,-1.,float('nan'),True):
            with self.assertRaises(ValueError): prepare(x,rest,40.,force_tolerance=tolerance)


if __name__=='__main__': unittest.main()
