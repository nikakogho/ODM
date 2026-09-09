import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from simulation.scripts.inspect_measurement_campaign import inspect,relative_file
from simulation.tests import test_measurement_record as record_tests

ROOT=Path(__file__).resolve().parents[2]


class MeasurementCampaignTests(unittest.TestCase):
    def fixture(self,root):
        entries=[]
        for i in range(2):
            config=json.dumps({'synthetic_configuration':i}).encode(); (root/f'config{i}.json').write_bytes(config)
            record=record_tests.MeasurementRecordTests().fixture(); record['record_id']=f'synthetic-{i}'; record['experiment_group']=f'group-{i}'
            record['configuration_sha256']=hashlib.sha256(config).hexdigest()
            (root/f'record{i}.json').write_text(json.dumps(record)); entries.append(dict(record=f'record{i}.json',configuration=f'config{i}.json'))
        catalogue=root/'campaign.json'; catalogue.write_text(json.dumps({'schema_version':1,'entries':entries})); return catalogue

    def test_two_configurations_are_snapshotted_without_physical_claim(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); catalogue=self.fixture(root); result,records,configs,snapshots,raw=inspect(catalogue)
            self.assertEqual(result['configurations'],2); self.assertEqual(result['records'],2)
            self.assertEqual(result['declared_physical_held_out_records'],0); self.assertEqual(len(snapshots),5)
            self.assertEqual(raw,catalogue.read_bytes()); self.assertEqual(len(configs),2)

    def test_cross_configuration_group_leakage_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); catalogue=self.fixture(root)
            for i,partition in enumerate(('held_out','calibration')):
                path=root/f'record{i}.json'; record=json.loads(path.read_text()); record.update(origin='measured',partition=partition,experiment_group='same-experiment')
                record['channels']['load']['standard_uncertainty']=.1; path.write_text(json.dumps(record))
            # These are deliberately fabricated parser fixtures, not evidence.
            with self.assertRaisesRegex(ValueError,'leaks'): inspect(catalogue)

    def test_configuration_mutation_and_duplicate_record_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); catalogue=self.fixture(root); (root/'config1.json').write_bytes(b'{}')
            with self.assertRaisesRegex(ValueError,'binding'): inspect(catalogue)
            catalogue=self.fixture(root); data=json.loads(catalogue.read_text()); data['entries'].append(data['entries'][0]); catalogue.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError,'Duplicate'): inspect(catalogue)

    def test_escaping_absolute_and_ambiguous_paths_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); self.fixture(root)
            for value in ('../outside.json','/outside.json','C:/outside.json','a/../record0.json','./record0.json','a//b','record0.json:stream',True):
                with self.subTest(value=value),self.assertRaises(ValueError): relative_file(root,value)

    def test_strict_catalogue_schema(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); catalogue=self.fixture(root)
            for data in ({'schema_version':True,'entries':[]},{'schema_version':1,'entries':[]},{'schema_version':1,'entries':[{}]},{'schema_version':1,'entries':[],'extra':1}):
                catalogue.write_text(json.dumps(data))
                with self.assertRaises(ValueError): inspect(catalogue)
            catalogue.write_bytes(b'{"schema_version":1,"schema_version":1,"entries":[]}')
            with self.assertRaises(ValueError): inspect(catalogue)

    def test_cli_preserves_exact_files_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); catalogue=self.fixture(root); output=root/'out'
            command=[sys.executable,str(ROOT/'simulation/scripts/inspect_measurement_campaign.py'),'--catalogue',str(catalogue),'--output',str(output)]
            run=subprocess.run(command,cwd=ROOT,capture_output=True,text=True,timeout=30)
            self.assertEqual(run.returncode,0,run.stderr)
            result=json.loads((output/'summary.json').read_text()); self.assertTrue(result['sources_unchanged']); self.assertTrue(result['inputs_unchanged'])
            for i in range(2): self.assertEqual((output/f'record-{i:04d}.json').read_bytes(),(root/f'record{i}.json').read_bytes())
            self.assertNotEqual(subprocess.run(command,capture_output=True,timeout=30).returncode,0)


if __name__=='__main__': unittest.main()
