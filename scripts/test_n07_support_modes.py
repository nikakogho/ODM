import copy,unittest
from types import SimpleNamespace
import numpy as np
from scripts import n07_mission as p


class SupportTests(unittest.TestCase):
    def test_default_guides_unchanged(self):
        m=SimpleNamespace(mechanical=SimpleNamespace(size=18));c=p.reference();p.validate_config(c)
        self.assertEqual(p.constraints(m,c,'lift'),(0,2,3,4,5,10,12,13,14,15))

    def test_free_branch_drops_all_guides_only_after_transfer(self):
        m=SimpleNamespace(mechanical=SimpleNamespace(size=18));c={**p.reference(),'support_mode':'free-after-transfer'}
        p.validate_config(c)
        for phase in ('slack','preload','settle'):self.assertEqual(len(p.constraints(m,c,phase)),10)
        for phase in ('lift','stop','brake_transfer','unload','hold'):self.assertEqual(p.constraints(m,c,phase),())

    def test_unknown_support_mode_rejected(self):
        c={**p.reference(),'support_mode':'invisible-guide'}
        with self.assertRaises(ValueError):p.validate_config(c)

    def test_strap_observation_matches_force_law(self):
        c=p.a.reference();m,env,s,_=p.a.build(c);q=np.array(s.drive.q);v=np.zeros_like(q);q[m.mechanical.size-7]-=.04
        rows=p.strap_observations(m,env,q,v)
        self.assertEqual(len(rows),2)
        for row,spring in zip(rows,env.springs):
            force=spring.evaluate(m.mechanical,q,v)[0]
            self.assertAlmostEqual(row['tension_N'],np.linalg.norm(force[m.mechanical.size-8:m.mechanical.size-5]))
