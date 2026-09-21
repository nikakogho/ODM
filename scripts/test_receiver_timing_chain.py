import sys
import json
import subprocess
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
from scripts.run_receiver_timing_chain import run_component,compare_unload


class ChainDispatchTests(unittest.TestCase):
    def test_arguments_and_stdout_are_scoped_and_restored(self):
        before=sys.argv
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'log.txt'
            def fake(*args,**kwargs):
                self.assertEqual(sys.argv,['scripts/run_receiver_unload.py','--output','example'])
                self.assertEqual(kwargs,dict(run_name='__main__'));print('component output')
            with patch('scripts.run_receiver_timing_chain.runpy.run_path',side_effect=fake):
                run_component('run_receiver_unload',['--output','example'],path)
            self.assertEqual(path.read_text().strip(),'component output')
        self.assertIs(sys.argv,before)

    def test_failures_propagate_without_leaking_argv(self):
        before=sys.argv
        with tempfile.TemporaryDirectory() as folder:
            for failure in (SystemExit(2),RuntimeError('physics failed')):
                with patch('scripts.run_receiver_timing_chain.runpy.run_path',side_effect=failure):
                    with self.assertRaises(RuntimeError):run_component('run_receiver_unload',[],Path(folder)/'log')
                self.assertIs(sys.argv,before)
            with patch('scripts.run_receiver_timing_chain.runpy.run_path',side_effect=SystemExit(0)):
                run_component('run_receiver_unload',[],Path(folder)/'log')
        self.assertIs(sys.argv,before)

    def test_unknown_component_and_nonstring_args_rejected(self):
        with patch('scripts.run_receiver_timing_chain.runpy.run_path') as execute:
            for name,arguments in (('arbitrary',[]),('run_receiver_unload',[1]),('run_receiver_unload',())):
                with self.assertRaises(ValueError):run_component(name,arguments,Path('unused.log'))
            execute.assert_not_called()

    def test_reuse_mismatch_refused_before_any_output(self):
        with tempfile.TemporaryDirectory() as folder:
            base=Path(folder);brake=base/'brake';brake.mkdir()
            (brake/'manifest.json').write_text(json.dumps(dict(duration_s=.08,brake_rise_s=.04,capacity_Nm=150.,profile=dict(delay_s=.04,rise_s=.04))))
            result=subprocess.run([sys.executable,'scripts/run_receiver_timing_chain.py','--design','absent-design','--origin','absent-origin','--settling','absent-settling','--output',str(base/'out'),'--existing-brake',str(brake),'--duration','.05','--brake-rise','.01'],capture_output=True,text=True,timeout=30)
            self.assertEqual(result.returncode,2);self.assertIn('exact requested timing profile',result.stderr)
            self.assertFalse((base/'out').exists())

    def test_exact_case_comparison_does_not_ignore_changed_state(self):
        with tempfile.TemporaryDirectory() as folder:
            left=Path(folder)/'left';right=Path(folder)/'right';left.mkdir();right.mkdir()
            for name in ('1e-07.json','1e-08.json'):
                for root in (left,right):(root/name).write_text('{"physical":[1.0],"events":[]}')
            self.assertTrue(compare_unload(left,right)['passed'])
            (right/'1e-08.json').write_text('{"physical":[1.001],"events":[]}')
            self.assertFalse(compare_unload(left,right)['passed'])


if __name__=='__main__':unittest.main()
