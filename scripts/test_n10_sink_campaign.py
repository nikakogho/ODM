import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts import run_n10_sink_campaign as a


class Tests(unittest.TestCase):
    def baseline(self,path):
        path.write_text(json.dumps(dict(condition='healthy',tolerance=1e-7,passed=True,failure=None,terminal=None,checks={'completed':True},source_manifest=a.service.sources(),elapsed_s=1.)))
    def test_only_refinement_reuses_baseline_other_states_start_fresh(self):
        calls=[]
        def run(output,**kw):calls.append(kw);return dict(passed=True,failure=None,terminal=None,elapsed_s=0.)
        with tempfile.TemporaryDirectory() as root,patch.object(a.service,'run',run),patch.object(a.compare,'run',return_value=dict(passed=True,outcome='synthetic')):
            root=Path(root);baseline=root/'baseline';self.baseline(baseline)
            r=a.run(baseline,root/'campaign')
        self.assertTrue(r['passed']);self.assertEqual(len(calls),7)
        self.assertEqual(calls[0],dict(condition='healthy',tolerance=1e-8))
        self.assertEqual([c['condition'] for c in calls[1:]],['full_battery']*2+['full_open_dump']*2+['full_hot_dump']*2)
    def test_failed_healthy_refinement_does_not_start_faults(self):
        with tempfile.TemporaryDirectory() as root,patch.object(a.service,'run',return_value=dict(passed=False,failure='physical failure',terminal=None,elapsed_s=0.)),patch.object(a.compare,'run') as comparison:
            root=Path(root);baseline=root/'baseline';self.baseline(baseline)
            r=a.run(baseline,root/'campaign')
        self.assertFalse(r['passed']);self.assertEqual(len(r['cases']),2);comparison.assert_not_called()
    def test_unqualified_baseline_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            root=Path(root);baseline=root/'baseline';self.baseline(baseline)
            doc=json.loads(baseline.read_bytes());doc['passed']=False;baseline.write_text(json.dumps(doc))
            with self.assertRaises(ValueError):a.run(baseline,root/'campaign')
            self.assertFalse((root/'campaign').exists())


if __name__=='__main__':unittest.main()
