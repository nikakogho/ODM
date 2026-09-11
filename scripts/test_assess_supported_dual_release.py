import json,unittest
from pathlib import Path
from scripts.assess_supported_dual_release import assess


class ReleaseTests(unittest.TestCase):
    def test_retained_runs_and_reject_lost_heat(self):
        rows=[json.loads(Path('work/'+name+'/summary.json').read_text()) for name in ('r13-articulated-dual-release-v1','r13-articulated-dual-release-half-v1','r13-articulated-dual-hold-v1')]
        self.assertTrue(assess(*rows)['passed']);rows[1]['final_state']['drive']['friction_heat'][1]=0.
        self.assertFalse(assess(*rows)['passed'])


if __name__=='__main__':unittest.main()
