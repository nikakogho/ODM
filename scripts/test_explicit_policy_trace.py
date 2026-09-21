import copy,json,unittest
from pathlib import Path
from scripts import run_explicit_policy_trace as trace


class Tests(unittest.TestCase):
    def setUp(self):
        root=Path('work/r30-explicit-tilted-50ms-v1')
        self.manifest=json.loads((root/'manifest.json').read_text());self.summary=json.loads((root/'summary.json').read_text());self.case=json.loads((root/'1e-08.json').read_text())
        self.model=trace.inputs.parse(Path('work/r30-initial-parameter-checks-v4/tilted_equipment_compact-design.json').read_bytes())[0]

    def test_original_admitted(self):
        trace.validate_reference(self.model,self.manifest,self.summary,self.case)

    def test_changed_clock_events_policy_or_origin_refused(self):
        for change in ('clock','event','policy','ledger','missing','mode'):
            c=copy.deepcopy(self.case)
            if change=='clock':c['samples'][1]['time']+=.001
            if change=='event':c['samples'][1]['events']=[dict(time=.001)]
            if change=='policy':c['maximum_step_s']=.0002
            if change=='ledger':c['samples'][0]['numerical_defect']=.001
            if change=='missing':c['samples'].pop()
            if change=='mode':c['samples'][0]['modes']=[0,2]
            with self.subTest(change=change),self.assertRaises(ValueError):trace.validate_reference(self.model,self.manifest,self.summary,c)

    def test_failed_parent_or_changed_model_refused(self):
        summary={**self.summary,'passed':False}
        with self.assertRaises(ValueError):trace.validate_reference(self.model,self.manifest,summary,self.case)
        manifest=copy.deepcopy(self.manifest);manifest['model']['anchor'][0]+=.01
        with self.assertRaises(ValueError):trace.validate_reference(self.model,manifest,self.summary,self.case)

    def test_nonfinite_boolean_or_string_clock_refused(self):
        for value in (float('nan'),float('inf'),False,'0'):
            c=copy.deepcopy(self.case);c['samples'][0]['time']=value
            with self.subTest(value=value),self.assertRaises(ValueError):trace.validate_reference(self.model,self.manifest,self.summary,c)


if __name__=='__main__':unittest.main()
