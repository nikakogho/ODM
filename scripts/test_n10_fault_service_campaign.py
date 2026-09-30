import io,tempfile,unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch
from scripts import run_n10_fault_service_campaign as a


class Tests(unittest.TestCase):
    def test_all_six_fresh_cases_keep_fault_and_nominal_verdicts_separate(self):
        calls=[]
        def run(output,**kw):
            calls.append((output.name,kw));return dict(passed=False,verified=True,outcome='test-only',elapsed_s=0.)
        with tempfile.TemporaryDirectory() as root,redirect_stdout(io.StringIO()),patch.object(a.driver,'run',run),patch.object(a.comparison,'run',return_value={'passed':True}):
            report=a.run(Path(root)/'campaign')
        self.assertTrue(report['passed']);self.assertEqual(len(calls),6)
        self.assertEqual([c[1]['scenario'] for c in calls],['no_release']*2+['slow_release']*2+['blocked_exhaust']*2)
        self.assertEqual([c[1]['tolerance'] for c in calls],[1e-7,1e-8]*3)
        self.assertTrue(all(not r['nominal_passed'] for r in report['cases']))

    def test_unverified_case_stops_without_a_comparison_claim(self):
        with tempfile.TemporaryDirectory() as root,redirect_stdout(io.StringIO()),patch.object(a.driver,'run',return_value=dict(passed=False,verified=False,outcome='test-failure',elapsed_s=0.)),patch.object(a.comparison,'run') as compare:
            report=a.run(Path(root)/'campaign')
        self.assertFalse(report['passed']);self.assertEqual(len(report['cases']),1);compare.assert_not_called()


if __name__=='__main__':unittest.main()
