from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class Tests(unittest.TestCase):
    def test_invalid_duration_refused_before_input_or_output(self):
        root=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            output=Path(directory)/'output'
            for duration in ('nan','inf','-1','0','0.1'):
                result=subprocess.run([sys.executable,str(root/'scripts/run_explicit_receiver_interval.py'),
                    '--design','missing.json','--input','missing.json','--output',str(output),'--duration',duration],
                    cwd=root,capture_output=True,text=True,timeout=15)
                self.assertNotEqual(result.returncode,0)
                self.assertIn('Duration from 0.1 to 5 ms',result.stderr)
                self.assertFalse(output.exists())

    def test_existing_output_refused_without_touching_it(self):
        root=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            marker=Path(directory)/'keep.txt';marker.write_text('existing evidence')
            result=subprocess.run([sys.executable,str(root/'scripts/run_explicit_receiver_interval.py'),
                '--design','missing.json','--input','missing.json','--output',directory],
                cwd=root,capture_output=True,text=True,timeout=15)
            self.assertNotEqual(result.returncode,0)
            self.assertIn('Fresh output required',result.stderr)
            self.assertEqual(marker.read_text(),'existing evidence')


if __name__=='__main__':unittest.main()
