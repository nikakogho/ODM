import copy,json,unittest
from pathlib import Path
from scripts.compare_configured_refinement import compare


class CompareTests(unittest.TestCase):
    def test_identity_and_negative_ledger_or_physical_change(self):
        # Synthetic paired reports exercise the checker, not a claimed real refinement.
        a=json.loads(Path('work/r24-aligned-traction-v1/run/summary.json').read_text());b=copy.deepcopy(a);b['input_document']['dt_scale']/=2
        self.assertTrue(compare(a,b)['passed'])
        b['final_state']['hybrid']['drive']['environment_heat']+=.01
        self.assertFalse(compare(a,b)['passed'])
        b['input_document']['observer']='elastic'
        with self.assertRaises(ValueError):compare(a,b)


if __name__=='__main__':unittest.main()
