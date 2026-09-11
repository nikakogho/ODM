import copy,json,unittest
from pathlib import Path
from scripts.assess_articulated_dual_campaign import assess,CASES


class AssessmentTests(unittest.TestCase):
    def test_retained_campaign_and_negative_ledger(self):
        root=Path('work/r26-articulated-eight-v1');rows={case+suffix:json.loads((root/(case+suffix)/'run/summary.json').read_text()) for case in CASES for suffix in ('','-half')}
        self.assertTrue(assess(rows)['passed']);bad=copy.deepcopy(rows)
        bad['weak-second-half']['final_state']['attachments'][1]['fracture_heat']+=.01
        self.assertFalse(assess(bad)['passed'])
        bad=copy.deepcopy(rows);bad['isolation']['input_document']['model']['mechanical']['cable']['mechanical']['dry_mass']+=1
        with self.assertRaises(ValueError):assess(bad)


if __name__=='__main__':unittest.main()
