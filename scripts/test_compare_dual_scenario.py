import copy,json,unittest
from pathlib import Path
from scripts.compare_dual_scenario import compare


class CompareTests(unittest.TestCase):
    def test_retained_pair_and_corrupted_anchor(self):
        root=Path('work/r26-articulated-eight-v1')
        a=json.loads((root/'capture/run/summary.json').read_text());b=json.loads((root/'capture-half/run/summary.json').read_text())
        self.assertTrue(compare(a,b)['passed']);b['final_state']['attachments'][0]['anchor'][0]+=.001
        self.assertFalse(compare(a,b)['passed'])


if __name__=='__main__':unittest.main()
