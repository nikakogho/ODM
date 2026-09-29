import copy,unittest
import numpy as np
from scripts import n08_decision as d,n08_cable_outputs as c


class Tests(unittest.TestCase):
    def test_force_budget_is_absolute_plus_relative(self):
        self.assertTrue(d.vector_comparison([[1000.,0.,0.]],[[1007.,0.,0.]],2.,.005)['passed'])
        self.assertFalse(d.vector_comparison([[1000.,0.,0.]],[[1008.,0.,0.]],2.,.005)['passed'])

    def test_nonfinite_or_mismatched_data_rejected(self):
        for a,b in (([[np.nan,0.,0.]],[[0.,0.,0.]]),([[0.,0.,0.]],[[0.,0.]])):
            with self.assertRaises(ValueError):d.vector_comparison(a,b,.002)

    def test_parameter_domain_rejected(self):
        for key,value in (('ea',0.),('rho',-.1),('viscosity',-.1),('ea',float('nan'))):
            with self.assertRaises(ValueError):c.fixture('sag',8,**{key:value})

    def test_free_flight_and_energy_then_refinement(self):
        coarse=c.fixture('slack_pickup',1);coarse['duration_s']=.01
        a=c.run(coarse);b=c.run(coarse,fraction=.1,tolerance=1e-10)
        self.assertTrue(a['passed']);self.assertTrue(d.compare(a,b)['passed'])
        p0=np.array(a['samples'][0]['endpoint_position_m']);v0=np.array(a['samples'][0]['endpoint_velocity_m_s'])
        np.testing.assert_allclose(a['samples'][-1]['endpoint_position_m'],p0+.01*v0,atol=1e-12)
        changed=copy.deepcopy(b);changed['config']['ea_N']*=2
        with self.assertRaisesRegex(ValueError,'physical'):d.compare(a,changed)
        changed=copy.deepcopy(b);changed['config']['external'][0,0]+=1e-6
        with self.assertRaisesRegex(ValueError,'external'):d.compare(a,changed)


if __name__=='__main__':unittest.main()
