import copy,json,unittest
from pathlib import Path
from scripts import n09_capacity_compare as check


class Tests(unittest.TestCase):
    def setUp(self):self.row=json.loads(Path('work/n09-capacity8-v1/summary.json').read_text())
    def test_identity_passes(self):self.assertTrue(check.compare(self.row,self.row)['passed'])
    def test_force_and_event_changes_fail(self):
        for field in ('force','event'):
            other=copy.deepcopy(self.row)
            if field=='force':other['frames'][25]['outputs']['stop_force_N']+=20.
            else:other['events'][1]['time_s']+=.0002
            self.assertFalse(check.compare(self.row,other)['passed'])
    def test_missing_timeline_source_or_physics_rejects(self):
        for field in ('time','source','physics'):
            other=copy.deepcopy(self.row)
            if field=='time':other['frames'].pop()
            elif field=='source':other['sources']={}
            else:other['input']['payout']['stop_stiffness_N_m']*=2.
            with self.assertRaises(ValueError):check.compare(self.row,other)


if __name__=='__main__':unittest.main()
