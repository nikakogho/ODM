import copy
import hashlib
import json
from pathlib import Path
import tempfile
import subprocess
import sys
import unittest
from simulation.src.odm_sim.measurement_record import parse_record,import_record,audit_partitions


class MeasurementRecordTests(unittest.TestCase):
    def fixture(self):
        return {'schema_version':1,'record_id':'synthetic-example','experiment_group':'run-1',
                'origin':'synthetic','partition':'diagnostic','acquired_at':'2026-09-09T00:00:00+00:00',
                'specimen_id':'no-hardware','procedure_id':'format-test','configuration_sha256':hashlib.sha256(b'{}').hexdigest(),
                'operator_or_source':'unit test generator','time_s':[0.,.001,.002],
                'channels':{'load':{'quantity':'force','unit':'N','values':[0.,1.,2.],
                                   'standard_uncertainty':0.,'sensor_id':'synthetic','calibration_id':'not-applicable-synthetic',
                                   'frame':'laboratory','sign_convention':'positive tensile'}},
                'notes':'Synthetic parser fixture; not measured evidence.'}

    def parse(self,data): return parse_record(json.dumps(data).encode())

    def test_exact_bytes_and_owned_document(self):
        data=self.fixture(); raw=json.dumps(data).encode(); record=parse_record(raw)
        self.assertEqual(record.raw_bytes,raw); self.assertEqual(record.sha256,hashlib.sha256(raw).hexdigest())
        self.assertEqual(record.sample_count,3); self.assertEqual(record.end_s,.002)
        document=record.document(); document['time_s'][1]=999
        self.assertEqual(record.document()['time_s'][1],.001)

    def test_nonfinite_boolean_and_clock_errors(self):
        for value in (float('nan'),float('inf'),True,'1',None):
            for target in ('time','channel','uncertainty'):
                data=self.fixture()
                if target=='time': data['time_s'][1]=value
                if target=='channel': data['channels']['load']['values'][1]=value
                if target=='uncertainty': data['channels']['load']['standard_uncertainty']=value
                with self.subTest(value=value,target=target),self.assertRaises(ValueError): self.parse(data)
        for times in ([0.,0.,1.],[1.,0.,2.],[-1.,0.,1.],[0.],[]):
            data=self.fixture(); data['time_s']=times
            with self.assertRaises(ValueError): self.parse(data)

    def test_schema_units_metadata_and_counts_fail_closed(self):
        for change in ('version','extra','missing','unit','quantity','samples','timezone','hash','empty','duplicate'):
            data=self.fixture()
            if change=='version': data['schema_version']=True
            if change=='extra': data['unknown']=1
            if change=='missing': del data['procedure_id']
            if change=='unit': data['channels']['load']['unit']='kN'
            if change=='quantity': data['channels']['load']['quantity']=[]
            if change=='samples': data['channels']['load']['values']=[0.]
            if change=='timezone': data['acquired_at']='2026-09-09T00:00:00'
            if change=='hash': data['configuration_sha256']='ABC'
            if change=='empty': data['channels']['load']['sensor_id']=' '
            raw=json.dumps(data).encode()
            if change=='duplicate': raw=raw[:-1]+b',"record_id":"overwritten"}'
            with self.subTest(change=change),self.assertRaises(ValueError): parse_record(raw)

    def test_synthetic_cannot_be_physical_validation(self):
        for partition in ('calibration','held_out'):
            data=self.fixture(); data['partition']=partition
            with self.assertRaises(ValueError): self.parse(data)
        data=self.fixture(); data['origin']='measured'
        with self.assertRaises(ValueError): self.parse(data)
        data['channels']['load']['standard_uncertainty']=.1
        self.assertEqual(self.parse(data).origin,'measured')

    def test_real_file_configuration_binding(self):
        with tempfile.TemporaryDirectory() as folder:
            folder=Path(folder); record=folder/'record.json'; config=folder/'config.json'
            record.write_text(json.dumps(self.fixture())); config.write_bytes(b'{}')
            self.assertEqual(import_record(record,config).sample_count,3)
            config.write_bytes(b'{"changed":true}')
            with self.assertRaises(ValueError): import_record(record,config)

    def test_partition_group_leakage_and_duplicate_rejection(self):
        first=self.fixture(); first['origin']='measured'; first['partition']='held_out'
        first['channels']['load']['standard_uncertainty']=.1
        second=copy.deepcopy(first); second['record_id']='second'; second['partition']='calibration'
        with self.assertRaises(ValueError): audit_partitions([self.parse(first),self.parse(second)])
        second['experiment_group']='independent-run'
        result=audit_partitions([self.parse(first),self.parse(second)])
        self.assertEqual(result['declared_physical_held_out_records'],1)
        with self.assertRaises(ValueError): audit_partitions([self.parse(first),self.parse(first)])
        with self.assertRaises(ValueError): audit_partitions([])

    def test_cli_preserves_inputs_and_refuses_invalid_or_overwrite(self):
        root=Path(__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory() as folder:
            folder=Path(folder); record=folder/'record.json'; config=folder/'config.json'; output=folder/'output'
            raw=json.dumps(self.fixture()).encode(); record.write_bytes(raw); config.write_bytes(b'{}')
            def run(target):
                return subprocess.run([sys.executable,str(root/'simulation/scripts/inspect_measurement_records.py'),
                    '--configuration',str(config),'--output',str(target),str(record)],cwd=root,capture_output=True,text=True,timeout=30)
            result=run(output); self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual((output/'input-0000.json').read_bytes(),raw)
            report=json.loads((output/'summary.json').read_text()); self.assertEqual(report['declared_physical_held_out_records'],0)
            self.assertTrue(report['sources_unchanged']); self.assertNotEqual(run(output).returncode,0)
            config.write_bytes(b'{"changed":true}'); bad=folder/'bad'
            self.assertNotEqual(run(bad).returncode,0); self.assertFalse(bad.exists())


if __name__=='__main__': unittest.main()
