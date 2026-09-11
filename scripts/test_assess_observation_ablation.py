import json,unittest
from pathlib import Path
from scripts.assess_observation_ablation import assess


class AblationTests(unittest.TestCase):
    def test_retained_ablation_and_reject_changed_physics(self):
        a=json.loads(Path('work/r24-aligned-traction-4s-v1/run/summary.json').read_text());b=json.loads(Path('work/r24-aligned-elastic-4s-v1/run/summary.json').read_text())
        self.assertTrue(assess(a,b)['same_complete_physical_state'])
        b['input_document']['model']['mechanical']['ea']+=1
        with self.assertRaises(ValueError):assess(a,b)


if __name__=='__main__':unittest.main()
