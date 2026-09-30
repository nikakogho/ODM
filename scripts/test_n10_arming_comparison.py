import copy,json,unittest
from pathlib import Path
from work import n10_arming_comparison as comparison


class Tests(unittest.TestCase):
    def data(self):
        return [json.loads((Path(p)/name).read_bytes()) for p in ('work/n10-arming-restricted-inlets-v1','work/n10-arming-active-subspace-v1') for name in ('protocol.json','1e-07.json')]

    def test_identical_physics_reduction_passes_and_changes_reject(self):
        pa,a,pb,b=self.data();self.assertTrue(all(comparison.compare(a,b,pa,pb).values()))
        for key,value in (('charge_s',5.),('release_s',20.)):
            wrong=copy.deepcopy(pb);wrong[key]=value
            with self.assertRaises(ValueError):comparison.compare(a,b,pa,wrong)
        wrong=copy.deepcopy(pb);wrong['parameters']['supply']['caliper']['supply_area']*=2
        with self.assertRaises(ValueError):comparison.compare(a,b,pa,wrong)
        wrong=copy.deepcopy(b);wrong['first_sampled_ready_s']+=.1
        self.assertFalse(all(comparison.compare(a,wrong,pa,pb).values()))
        wrong=copy.deepcopy(b);wrong['phases'][-1]['state'][3]+=1.
        self.assertFalse(all(comparison.compare(a,wrong,pa,pb).values()))


if __name__=='__main__':unittest.main()
