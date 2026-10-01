import json,unittest
from pathlib import Path
import numpy as np
from work import n11_connected_frame as frame,n11_coupled_static as coupled


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p=Path('work/n11-light-sections-v1/50x3');cls.original=json.loads((p/'input.json').read_bytes());d=json.loads((p/'design.json').read_bytes())
        cls.c,cls.d=frame.build(cls.original,d,.05,.003,'left_front');cls.m=coupled.Model(cls.c,cls.d,json.loads(coupled.route.DETAIL.read_bytes()),1e7,1e5)

    def test_single_root_and_connected_positive_stiffness(self):
        self.assertEqual(len(self.m.roots),1);self.assertEqual(len(self.m.members),12)
        self.assertGreater(min(np.linalg.eigvalsh(self.m.Kactive)),0.)
        np.testing.assert_allclose(self.m.Kactive,self.m.Kactive.T,atol=1e-8)

    def test_old_bars_replaced_not_duplicated(self):
        self.assertFalse(any(p['name'].startswith('frame_bar_') for p in self.c['package']['components']))
        self.assertEqual(sum(p['name'].startswith('frame_bar_') for p in self.original['package']['components']),4)
        material=sum(p['mass_kg'] for p in self.c['package']['components'] if p['name'].startswith(('mount_light_','light_')))
        self.assertAlmostEqual(material,sum(m for m,p,B in self.m.samples),places=10)

    def test_original_rest_lengths_and_inputs_preserved(self):
        np.testing.assert_array_equal([s['rest_m'] for s in self.original['straps']],self.m.rest)
        self.assertEqual(self.c['person'],self.original['person'])
        with self.assertRaises(ValueError):frame.build(self.original,self.d,.05,.003,'invented')

    def test_pretension_is_declared_before_solve_and_preserves_EA(self):
        p=Path('work/n11-light-sections-v1/50x3/design.json');d=json.loads(p.read_bytes())
        c,out=frame.build(self.original,d,.05,.003,'left_front',50.)
        self.assertEqual(out['pretension_redesign']['additional_N'],50.)
        for old,new in zip(self.original['straps'],c['straps']):
            self.assertAlmostEqual(old['rest_m']*old['stiffness_N_m'],new['rest_m']*new['stiffness_N_m'],places=8)
            self.assertAlmostEqual(new['stiffness_N_m']*(old['rest_m']-new['rest_m']),50.,places=7)
        with self.assertRaises(ValueError):frame.build(self.original,d,.05,.003,'left_front',float('nan'))

    def test_six_branch_redesign_is_fixed_and_preserves_retained_straps(self):
        d=json.loads(Path('work/n11-light-sections-v1/50x3/design.json').read_bytes())
        c,out=frame.build(self.original,d,.05,.003,'left_front',six_branch=True)
        self.assertEqual(c['straps'],[self.original['straps'][j] for j in [0,1,2,3,5,6]])
        self.assertEqual(out['strap_topology_redesign']['removed_original_indices'],[4,7])
        self.assertEqual(len(self.original['straps']),8)


if __name__=='__main__':unittest.main()
