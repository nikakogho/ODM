import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class PreparedFixtureCLITests(unittest.TestCase):
    def test_explicit_fixture_is_bound_and_balanced(self):
        root=Path(__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory() as folder:
            folder=Path(folder); source=folder/'input.json'; output=folder/'output'
            raw=json.dumps({'rows':[{'mesh':8,'positions':[[2.,0.,0.],[2.,0.,1.00001],[2.,0.,2.00002]],'reference_lengths':[1.,1.]}]}).encode()
            source.write_bytes(raw)
            command=[sys.executable,str(root/'simulation/scripts/prepare_r13_tail_load_fixture.py'),'--source',str(source),'--output',str(output)]
            result=subprocess.run(command,cwd=root,capture_output=True,text=True,timeout=60)
            self.assertEqual(result.returncode,0,result.stderr)
            report=json.loads((output/'summary.json').read_text()); row=report['rows'][0]
            self.assertIsNone(row['failure']); self.assertLess(row['loaded_free_force_residual_N'],1e-6)
            self.assertEqual(report['source_fixture_sha256'],hashlib.sha256(raw).hexdigest())
            self.assertEqual((output/'input-fixture.json').read_bytes(),raw)
            self.assertTrue(report['source_fixture_unchanged']); self.assertEqual(row['reference_lengths'],[1.,1.])
            invalid=folder/'invalid'; command[command.index('--output')+1]=str(invalid)
            result=subprocess.run(command+['--target','nan'],cwd=root,capture_output=True,text=True,timeout=60)
            self.assertNotEqual(result.returncode,0); self.assertFalse(invalid.exists())
            result=subprocess.run(command+['--force-tolerance','0.00001'],cwd=root,capture_output=True,text=True,timeout=60)
            self.assertNotEqual(result.returncode,0); self.assertFalse(invalid.exists())


if __name__=='__main__': unittest.main()
