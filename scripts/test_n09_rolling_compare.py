import copy,unittest
from unittest.mock import patch
import numpy as np
from scripts import n09_rolling_compare as check


class Tests(unittest.TestCase):
    def test_incomplete_and_stale_sources_reject(self):
        with self.assertRaisesRegex(ValueError,'Complete'):check.history(dict(completed=False))
        with self.assertRaisesRegex(ValueError,'Exact source'):check.history(dict(completed=True,passed=True,sources_unchanged=True,sources={}))

    def sample(self):
        return dict(position=[0.,0.,0.],velocity=[0.,0.,0.],force=[1600.,0.,0.],angle=0.,surface_speed=0.,material_length=8.,material_speed=0.,heat=0.)

    def run_pair(self,key=None,value=None):
        left=self.sample();right=copy.deepcopy(left)
        if key:right[key]=value
        row=dict(sources={'source':'hash'},peaks=dict(guide_load_N=1600.))
        with patch.object(check,'history',side_effect=[(np.array([0.,1.]),{},[left,left]),(np.array([0.,1.]),{},[left,right])]):
            return check.compare(row,row)

    def test_equal_output_passes(self):self.assertTrue(self.run_pair()['passed'])

    def test_equal_force_magnitude_wrong_direction_fails(self):
        r=self.run_pair('force',[0.,1600.,0.]);self.assertFalse(r['passed']);self.assertFalse(r['errors']['force']['passed'])

    def test_motion_threshold_is_not_relaxed(self):
        self.assertTrue(self.run_pair('surface_speed',.0049)['passed'])
        self.assertFalse(self.run_pair('surface_speed',.0051)['passed'])
        self.assertFalse(self.run_pair('angle',.0051)['passed'])

    def test_different_case_or_clock_rejects(self):
        row=dict(sources={},peaks=dict(guide_load_N=0.))
        for case,times in [({'changed':1},[0.,1.]),({},[0.,2.])]:
            with patch.object(check,'history',side_effect=[(np.array([0.,1.]),{},[]),(np.array(times),case,[])]):
                with self.assertRaises(ValueError):check.compare(row,row)


if __name__=='__main__':unittest.main()
