import copy,unittest
import numpy as np
from work.n09_route_development import guide_equilibrium as r
from scripts.n09_guide_equilibrium_check import compare


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.row=r.run(8,4,16)

    def test_force_balance_has_correct_support_sign(self):
        x=self.row;self.assertTrue(x['passed']);self.assertTrue(x['sources_unchanged'])
        net=np.asarray(x['outlet_force_N'])+x['endpoint_force_N']+x['guide_reaction_N']
        self.assertLess(np.linalg.norm(net),.001);self.assertLess(x['force_residual_N'],.001)
        self.assertGreater(np.linalg.norm(x['guide_reaction_N']),2000.)
        self.assertGreater(x['penetration_m'],0.)

    def test_comparison_rejects_bad_evidence_and_changed_boundary(self):
        self.assertTrue(compare(self.row,self.row)['passed'])
        for key,value in (('passed',False),('sources_unchanged',False),('completed',False)):
            bad=copy.deepcopy(self.row);bad[key]=value
            with self.assertRaises(ValueError):compare(self.row,bad)
        bad=copy.deepcopy(self.row);bad['points'][-1,0]+=.001
        with self.assertRaises(ValueError):compare(self.row,bad)

    def test_force_direction_is_checked(self):
        bad=copy.deepcopy(self.row);bad['guide_reaction_N']=-bad['guide_reaction_N']
        self.assertFalse(compare(self.row,bad)['passed'])


if __name__=='__main__':unittest.main()
