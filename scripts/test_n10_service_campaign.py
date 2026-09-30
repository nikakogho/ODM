import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from scripts import run_n10_service_campaign as a


class Tests(unittest.TestCase):
    def test_each_direction_restarts_with_independent_tolerance_pair(self):
        calls=[]
        def run(output,**kw):
            calls.append((output.name,kw));return dict(passed=True,verified=True,outcome='test-only',elapsed_s=0.)
        with tempfile.TemporaryDirectory() as root,patch.object(a.driver,'run',run),patch.object(a.comparison,'run',return_value={'passed':True}):
            report=a.run(Path(root)/'campaign')
        self.assertTrue(report['passed']);self.assertEqual([c[0] for c in calls],[c[0] for c in a.CASES])
        self.assertEqual([c[1]['travel'] for c in calls],[-.1,-.1,.1,.1])
        self.assertEqual([c[1]['tolerance'] for c in calls],[1e-7,1e-8,1e-7,1e-8])

    def test_failed_nominal_stops_campaign_without_claiming_comparison(self):
        with tempfile.TemporaryDirectory() as root,patch.object(a.driver,'run',return_value=dict(passed=False,verified=False,outcome='test-failure',elapsed_s=0.)),patch.object(a.comparison,'run') as compare:
            report=a.run(Path(root)/'campaign')
        self.assertFalse(report['passed']);self.assertEqual(len(report['cases']),1);compare.assert_not_called()


if __name__=='__main__':unittest.main()
