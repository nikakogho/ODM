"""Synthetic acceptance-tool tests; these are not physical solver evidence."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from simulation.tests.test_audit_r13_monolithic_campaign import synthetic_report

ROOT=Path(__file__).resolve().parents[2]


class FieldAuditCliTests(unittest.TestCase):
    def run_case(self,folder,report,fixture,output):
        path=folder/'report.json'; path.write_text(json.dumps(report))
        (folder/'input-fixture.json').write_bytes(fixture)
        command=[sys.executable,str(ROOT/'simulation/scripts/r1303_cable_field_audit.py'),'--output',str(folder/output),str(path)]
        return subprocess.run(command,capture_output=True,text=True,cwd=ROOT,timeout=30)

    def fixture(self):
        raw=json.dumps(dict(rows=[dict(mesh=m,positions=[[1.,0.,0.],[2.,0.,0.]],reference_lengths=[1.]) for m in (32,64)])).encode()
        report=synthetic_report(); report['fixture_sha256']=hashlib.sha256(raw).hexdigest()
        return report,raw

    def test_complete_zero_field_pass_and_overwrite_rejection(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder=Path(temporary); report,raw=self.fixture()
            result=self.run_case(folder,report,raw,'pass'); self.assertEqual(result.returncode,0,result.stderr)
            saved=json.loads((folder/'pass/summary.json').read_text())
            self.assertTrue(saved['passed']); self.assertTrue(saved['inputs_unchanged']); self.assertTrue(saved['sources_unchanged'])
            self.assertTrue(saved['comparisons']); self.assertIn(str(folder/'input-fixture.json'),saved['inputs'])
            self.assertNotEqual(self.run_case(folder,report,raw,'pass').returncode,0)

    def test_field_failure_provenance_failure_and_missing_axis(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder=Path(temporary); report,raw=self.fixture()
            report['rows'][0]['final_velocity'][1][1]=.1
            result=self.run_case(folder,report,raw,'field'); self.assertEqual(result.returncode,1,result.stderr)
            saved=json.loads((folder/'field/summary.json').read_text())
            self.assertFalse(saved['passed']); self.assertTrue(all(saved['aggregate_gates'].values()))
            report,raw=self.fixture(); report['fixture_sha256']='0'*64
            self.assertNotEqual(self.run_case(folder,report,raw,'digest').returncode,0)
            self.assertFalse((folder/'digest').exists())
            report,raw=self.fixture(); report['rows']=[r for r in report['rows'] if r['root_tolerance_m_s']==1e-8]
            self.assertEqual(self.run_case(folder,report,raw,'missing').returncode,1)
            report,raw=self.fixture(); report['rows'][0]['restart_exact']=False
            self.assertNotEqual(self.run_case(folder,report,raw,'invalid').returncode,0)
            self.assertFalse((folder/'invalid').exists())
