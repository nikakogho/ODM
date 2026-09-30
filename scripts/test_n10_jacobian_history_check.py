import copy,json,unittest
from pathlib import Path
from work.n10_jacobian_history_check import assess


class Tests(unittest.TestCase):
    def fixture(self):return json.loads(Path('work/n10-jacobian-reuse-benchmark-v1/summary.json').read_bytes())
    def test_actual_history_and_interior_corruption(self):
        d=self.fixture();self.assertTrue(assess(d)['passed'])
        bad=copy.deepcopy(d);bad['cases'][0]['runs'][1]['samples'][4]['v'][6]+=.001
        self.assertFalse(assess(bad)['passed'])
    def test_missing_clock_or_failed_parent_rejected(self):
        d=self.fixture();d['cases'][0]['runs'][1]['samples'][3]['time']+=1e-12
        with self.assertRaises(ValueError):assess(d)
        d=self.fixture();d['sources_unchanged']=False
        with self.assertRaises(ValueError):assess(d)


if __name__=='__main__':unittest.main()
