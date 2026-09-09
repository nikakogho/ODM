import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]


class MonolithicCampaignTests(unittest.TestCase):
    def fixture(self,path):
        # An unloaded-contact two-node axial spring balanced by exactly 40 N.
        raw=json.dumps({'rows':[{'mesh':2,'positions':[[2.,0.,0.],[3.000016,0.,0.]],'reference_lengths':[1.]}]}).encode()
        path.write_bytes(raw)
        return raw

    def run_cli(self,fixture,output,*args):
        return subprocess.run([sys.executable,str(ROOT/'simulation/scripts/probe_r13_monolithic_coulomb.py'),
            '--fixture',str(fixture),'--output',str(output),'--meshes','2','--duration','0.000002',
            '--steps','0.000001','--phase-budget','120',*args],capture_output=True,text=True,timeout=180,cwd=ROOT)

    def test_small_source_bound_full_campaign_and_replay(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); fixture=root/'fixture.json'; raw=self.fixture(fixture); output=root/'result'
            run=self.run_cli(fixture,output,'--warm-start')
            self.assertEqual(run.returncode,0,run.stderr)
            report=json.loads((output/'summary.json').read_text()); row=report['rows'][0]
            self.assertTrue(report['sources_unchanged']); self.assertTrue(report['fixture_unchanged'])
            self.assertTrue(report['warm_start'])
            self.assertEqual(report['fixture_sha256'],hashlib.sha256(raw).hexdigest())
            self.assertEqual((output/'input-fixture.json').read_bytes(),raw)
            self.assertIsNone(row['failure']); self.assertTrue(row['restart_exact'])
            self.assertEqual(len(row['trace']),2); self.assertGreater(row['maximum_tension_N'],39.999)
            self.assertEqual(row['maximum_element_normal_force_N'],0.)
            self.assertEqual(row['maximum_element_mean_friction_force_N'],0.)
            self.assertEqual(row['heat_J'],0.); self.assertGreater(row['numerical_loss_J'],0.)
            self.assertIn('no velocity smoothing',report['physical_parameters']['friction_law'])
            again=self.run_cli(fixture,output)
            self.assertNotEqual(again.returncode,0); self.assertIn('Refusing overwrite',again.stderr)

    def test_invalid_inputs_rejected_before_output(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); fixture=root/'fixture.json'; self.fixture(fixture)
            for i,args in enumerate((('--steps','nan'),('--duration','0.0000015'),('--root-tolerance','0'),('--meshes','99'))):
                with self.subTest(args=args):
                    output=root/f'bad{i}'; run=self.run_cli(fixture,output,*args)
                    self.assertNotEqual(run.returncode,0); self.assertFalse(output.exists())


if __name__=='__main__': unittest.main()
