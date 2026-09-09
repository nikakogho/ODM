import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from simulation.scripts.inspect_r13_contact_prefix import load_inputs


class DiagnosticTests(unittest.TestCase):
    def test_snapshot_ownership_and_wrong_fixture_rejection(self):
        with tempfile.TemporaryDirectory() as folder:
            folder=Path(folder); fixture=folder/'fixture.json'; report=folder/'report.json'
            fixture.write_text(json.dumps({'rows':[{'mesh':8}]}))
            original=fixture.read_bytes()
            data={'fixture_sha256':hashlib.sha256(original).hexdigest(),
                  'rows':[{'mesh':8,'trace':[{'time':.001}]}], 'physical_parameters':{'ea_N':7}}
            report.write_text(json.dumps(data))
            rb,fb,row,parameters,f=load_inputs(report,fixture,0)
            self.assertEqual(fb,original); self.assertEqual(parameters['ea_N'],7)
            fixture.write_text('{}')
            self.assertEqual(fb,original)
            with self.assertRaises(ValueError): load_inputs(report,fixture,0)
            fixture.write_bytes(original)
            data['rows'][0]['strain_width']=1e-7; report.write_text(json.dumps(data))
            with self.assertRaises(ValueError): load_inputs(report,fixture,0)
            data['rows'][0]['strain_width']=0; data['rows'][0]['trace']=[]
            report.write_text(json.dumps(data))
            with self.assertRaises(ValueError): load_inputs(report,fixture,0)


if __name__=='__main__': unittest.main()
