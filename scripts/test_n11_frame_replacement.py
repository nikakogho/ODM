import json,unittest
from pathlib import Path
import numpy as np
from work import n11_frame_replacement_screen as frame
from scripts import n11_tube_inventory as tubes


class Tests(unittest.TestCase):
    def test_four_closed_frame_members_and_owned_mass(self):
        c=json.loads(Path('work/n11-light-sections-v1/50x3/input.json').read_bytes());rows=frame.members(c,.05,.003)
        self.assertEqual(len(rows),4)
        ends=[tuple(p) for r in rows for p in (r['start_m'],r['end_m'])]
        self.assertEqual(len(set(ends)),4);self.assertTrue(all(ends.count(p)==2 for p in ends))
        parts=[p for r in rows for p in tubes.parts(r,c['package']['components'][0])]
        self.assertAlmostEqual(sum(p['mass_kg'] for p in parts),sum(r['mass_kg'] for r in rows),places=12)

    def test_stiffness_scaling_and_covariance(self):
        m=dict(start_m=[0,0,0],end_m=[1,0,0],outer_width_m=.05,wall_m=.003)
        K=frame.generous_stiffness(m);self.assertGreater(min(np.linalg.eigvalsh(K)),0)
        np.testing.assert_allclose(frame.generous_stiffness(dict(m,end_m=[2,0,0])),K/2)
        Q=np.array([[0,-1,0],[1,0,0],[0,0,1]])
        np.testing.assert_allclose(frame.generous_stiffness(dict(m,end_m=[0,1,0])),Q@K@Q.T)

    def test_exact_material_overlap_and_clearance(self):
        p=dict(name='p',center_m=[0,0,0],rotation=np.eye(3),dimensions_m=[1,1,1])
        self.assertEqual(len(frame.overlaps([p],[dict(p,name='q',center_m=[.9,0,0])])),1)
        self.assertEqual(frame.overlaps([p],[dict(p,name='q',center_m=[1.1,0,0])]),[])


if __name__=='__main__':unittest.main()
