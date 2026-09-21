import argparse
from pathlib import Path
import subprocess,sys,tempfile,unittest
from scripts.run_explicit_receiver_trace import count


class Tests(unittest.TestCase):
    def test_bounded_observation_count(self):
        for raw in ('2','10','20'):self.assertEqual(count(raw),int(raw))
        for raw in ('0','1','21','nan','2.5'):
            with self.assertRaises((ValueError,argparse.ArgumentTypeError)):count(raw)

    def test_bad_count_before_missing_inputs(self):
        root=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as folder:
            out=Path(folder)/'out'
            result=subprocess.run([sys.executable,str(root/'scripts/run_explicit_receiver_trace.py'),
                '--design','missing','--input','missing','--output',str(out),'--steps','21'],cwd=root,capture_output=True,text=True,timeout=20)
            self.assertNotEqual(result.returncode,0);self.assertIn('observation intervals',result.stderr);self.assertFalse(out.exists())

    def test_existing_output_untouched(self):
        root=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as folder:
            marker=Path(folder)/'keep';marker.write_text('evidence')
            result=subprocess.run([sys.executable,str(root/'scripts/run_explicit_receiver_trace.py'),
                '--design','missing','--input','missing','--output',folder],cwd=root,capture_output=True,text=True,timeout=20)
            self.assertNotEqual(result.returncode,0);self.assertIn('Fresh output required',result.stderr);self.assertEqual(marker.read_text(),'evidence')


if __name__=='__main__':unittest.main()
