import unittest
import json
from pathlib import Path
import numpy as np
from work import n09_offaxis_audit as audit


class Tests(unittest.TestCase):
    def test_unguided_saved_equilibrium_is_not_groove_only(self):
        _,m,e,_,_=audit.loader.load(Path('work/n09-supported-wave-v2-free8/summary.json'))
        saved=json.loads(Path('work/n09-offaxis-minimum-v2/summary.json').read_text())
        row=audit.metrics(m,e,saved)
        self.assertFalse(row['has_guide_contact']);self.assertFalse(row['groove_only'])
        self.assertEqual(sum(row['patch_sample_counts']),0)

    def test_shared_primitive_corner_is_symmetric_explicit_category(self):
        g=audit.guide.Guide((0.,0.,0.),outer_radius=.03,groove_major_radius=.032,groove_minor_radius=.006,half_width=.007)
        opening=np.sqrt(.006**2-.002**2);axis=np.array([0.,0.,1.])
        for sign,expected in [(1,5),(-1,6)]:
            delta=np.array([.031,0.,sign*(opening-.001)])
            depth,normal,k=audit.contact_patch(delta,axis,g,.0025)
            self.assertGreater(depth,0);self.assertEqual(k,expected)
            original=audit.guide.surface(delta,axis,g,.0025)
            self.assertEqual(depth,original[0]);np.testing.assert_array_equal(normal,original[1])

    def test_distinct_interior_rim_and_side(self):
        g=audit.guide.Guide((0.,0.,0.),outer_radius=.03,groove_major_radius=.032,groove_minor_radius=.006,half_width=.007)
        for point,expected in [([.028,0,0],0),([.031,0,.0065],1),([.02,0,.008],3),([.031,0,.008],7)]:
            depth,_,patch=audit.contact_patch(np.array(point),np.array([0.,0.,1.]),g,.0025)
            self.assertGreater(depth,0);self.assertEqual(patch,expected)

    def test_mirror_detects_nonmirrored_positions(self):
        A=dict(guide_axis=[1,0,0],guide_center=np.zeros(3),rope_points=np.array([[1.,2.,3.],[2.,3.,4.]]))
        B={**A,'rope_points':np.array([[-1.,2.,3.],[-2.,3.,4.]])}
        self.assertTrue(audit.mirror(A,B)['passed']);B['rope_points'][0,1]+=.01
        self.assertFalse(audit.mirror(A,B)['passed'])


if __name__=='__main__':unittest.main()
