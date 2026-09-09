import json
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class RadauCLITests(unittest.TestCase):
    def command(self,output,arguments):
        root=Path(__file__).resolve().parents[2]
        return subprocess.run([sys.executable,str(root/'simulation/scripts/probe_r13_radau_rotor.py'),'--output',str(output),*arguments],cwd=root,capture_output=True,text=True,timeout=60)

    def test_invalid_intervals_tolerances_and_mesh_are_rejected(self):
        cases=[['--duration','.0005','--macro-step','.001'],['--duration','.0015','--macro-step','.001'],
               ['--rtols','nan'],['--rtols','1e-20'],['--pulse-duration','0'],
               ['--atol-energy-J','0'],['--atol-velocity-m-s','-1'],['--meshes','999']]
        with tempfile.TemporaryDirectory() as folder:
            for i,args in enumerate(cases):
                output=Path(folder)/str(i); result=self.command(output,args)
                self.assertNotEqual(result.returncode,0,args)
                self.assertIn('error:',result.stderr,args)
                self.assertFalse(output.exists(),args)

    def test_single_macro_has_an_initial_state_restart(self):
        with tempfile.TemporaryDirectory() as folder:
            folder=Path(folder); fixture=folder/'fixture.json'; output=folder/'output'
            fixture.write_text(json.dumps({'rows':[{'mesh':8,'positions':[[2.,0.,0.],[2.,0.,1.]],'reference_lengths':[1.]}]}))
            result=self.command(output,['--fixture',str(fixture),'--meshes','8','--duration','.001','--macro-step','.001','--rtols','1e-6','--case-budget','30','--save-macro-states'])
            self.assertEqual(result.returncode,0,result.stderr)
            report=json.loads((output/'summary.json').read_text()); self.assertTrue(report['sources_unchanged'])
            self.assertTrue(report['fixture_unchanged'])
            self.assertEqual((output/'input-fixture.json').read_bytes(),fixture.read_bytes())
            self.assertEqual(report['fixture_sha256'],hashlib.sha256(fixture.read_bytes()).hexdigest())
            self.assertEqual(report['case_budget_s_per_phase'],30)
            self.assertEqual(len(report['rows']),1); row=report['rows'][0]
            self.assertIsNone(row['failure']); self.assertTrue(row['restart_exact'])
            self.assertAlmostEqual(row['trace'][-1]['time'],.001)
            snapshot=json.loads((output/'macro-8-1e-06-0001.json').read_text())
            self.assertEqual(snapshot['state'],row['final_state'])
            self.assertEqual(snapshot['fixture_sha256'],report['fixture_sha256'])
            self.assertEqual(snapshot['source_manifest'],report['source_manifest'])
            self.assertEqual(snapshot['time_s'],.001)


if __name__=='__main__': unittest.main()
