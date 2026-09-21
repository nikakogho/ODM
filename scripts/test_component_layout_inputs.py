import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import numpy as np
from scripts import component_layout_inputs as inputs


class Tests(unittest.TestCase):
    def document(self):
        provenance = dict(status='assumed', source='Synthetic test fixture, not hardware')
        return dict(schema='component-mass-layout-v1', name='Test only', units='kg-m-radians',
                    components=[dict(name='box', mass_kg=40., center_m=[0.,0.,0.], rotation=np.eye(3).tolist(),
                                     inertia=dict(method='uniform_box', full_dimensions_m=[.6,.6,.3], density_assumption='uniform'),
                                     provenance={name:copy.deepcopy(provenance) for name in ('mass_kg','center_m','rotation','inertia')})],
                    envelope=dict(full_dimensions_m=[.6,.6,.3], center_m=[0.,0.,0.],
                                  provenance={name:copy.deepcopy(provenance) for name in ('full_dimensions_m','center_m')}))

    def parse(self, doc): return inputs.parse(json.dumps(doc).encode())[0]

    def test_box_inputs_and_exact_document_roundtrip(self):
        doc=self.document(); result, restored=inputs.parse(json.dumps(doc).encode())
        self.assertEqual(doc, restored)
        np.testing.assert_allclose(result['aggregate'].inertia_kg_m2, np.diag((1.5,1.5,2.4)))
        self.assertTrue(result['envelope_screen']['necessary_bounds_pass'])

    def test_measured_tensor_keeps_provenance(self):
        doc=self.document(); item=doc['components'][0]
        item['inertia']=dict(method='tensor', com_tensor_kg_m2=np.diag((10.,15.,10.)).tolist())
        item['provenance']['inertia']=dict(status='measured', source='Synthetic parser test only, no real measurement')
        result, restored=inputs.parse(json.dumps(doc).encode())
        self.assertFalse(result['envelope_screen']['necessary_bounds_pass'])
        self.assertEqual(restored['components'][0]['provenance']['inertia']['status'], 'measured')

    def test_uniform_density_is_never_promoted_from_outer_dimensions(self):
        for field in ('status', 'density'):
            doc=self.document()
            if field=='status': doc['components'][0]['provenance']['inertia']['status']='measured'
            else: doc['components'][0]['inertia']['density_assumption']='unspecified'
            with self.assertRaises(ValueError): self.parse(doc)

    def test_missing_and_unknown_fields_rejected(self):
        for location in ('root','component','inertia','provenance','envelope'):
            for action in ('extra','missing'):
                doc=self.document()
                target={'root':doc,'component':doc['components'][0],'inertia':doc['components'][0]['inertia'],
                        'provenance':doc['components'][0]['provenance']['mass_kg'],'envelope':doc['envelope']}[location]
                if action=='extra': target['unexpected']=1
                else: target.pop(next(iter(target)))
                with self.subTest(location=location, action=action), self.assertRaises(ValueError): self.parse(doc)

    def test_duplicate_keys_and_oversize_refused(self):
        for raw in (b'{"schema":1,"schema":2}', b' '*1048577, b'\xff', 'not bytes'):
            with self.assertRaises(ValueError): inputs.parse(raw)

    def test_units_names_and_provenance(self):
        for case in ('units','blankname','duplicatename','blank_source','invalid_status','empty','too_many'):
            doc=self.document()
            if case=='units': doc['units']='mm'
            if case=='blankname': doc['components'][0]['name']=' '
            if case=='duplicatename': doc['components']*=2
            if case=='blank_source': doc['components'][0]['provenance']['center_m']['source']=' '
            if case=='invalid_status': doc['components'][0]['provenance']['mass_kg']['status']='verified'
            if case=='empty': doc['components']=[]
            if case=='too_many': doc['components']*=129
            with self.subTest(case=case), self.assertRaises(ValueError): self.parse(doc)

    def test_optional_envelope_and_offset_com(self):
        doc=self.document(); doc['envelope']=None
        other=copy.deepcopy(doc['components'][0]);other['name']='other';other['center_m']=[1.,0.,0.]
        doc['components'].append(other)
        result=self.parse(doc)
        self.assertIsNone(result['envelope_screen'])
        self.assertEqual(result['aggregate'].mass_kg,80.)
        np.testing.assert_allclose(result['aggregate'].center_m,(.5,0.,0.))
        np.testing.assert_allclose(result['aggregate'].inertia_kg_m2,np.diag((3.,23.,24.8)))

    def test_bad_geometry_and_nonfinite_values(self):
        for case in ('negative_mass','nan','infinite','boolean','reflection','nonphysical_tensor','unknown_method'):
            doc=self.document(); item=doc['components'][0]
            if case=='negative_mass': item['mass_kg']=-1.
            if case=='nan': item['center_m'][0]=float('nan')
            if case=='infinite': item['mass_kg']=float('inf')
            if case=='boolean': item['mass_kg']=True
            if case=='reflection': item['rotation'][0][0]=-1.
            if case=='nonphysical_tensor': item['inertia']=dict(method='tensor',com_tensor_kg_m2=np.diag((1.,1.,3.)).tolist())
            if case=='unknown_method': item['inertia']['method']='solid_cad'
            with self.subTest(case=case), self.assertRaises(ValueError): self.parse(doc)

    def test_extreme_json_number_refusal(self):
        doc=self.document(); doc['components'][0]['mass_kg']=10**1000
        with self.assertRaises(ValueError): self.parse(doc)
        raw=json.dumps(self.document()).replace('40.0', '1e400').encode()
        with self.assertRaises(ValueError): inputs.parse(raw)

    def test_actual_example_cli_and_immutable_output(self):
        root=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            output=Path(directory)/'audit'
            command=[sys.executable,str(root/'scripts/audit_component_layout.py'),'--input',str(root/'simulation/configs/component-layout-example.json'),'--output',str(output)]
            first=subprocess.run(command,cwd=root,capture_output=True,text=True,timeout=15)
            self.assertEqual(first.returncode,0,first.stderr)
            raw=(output/'summary.json').read_bytes(); report=json.loads(raw)
            self.assertTrue(report['audit_completed'])
            self.assertEqual(report['aggregate']['mass_kg'],5.)
            self.assertAlmostEqual(report['aggregate']['center_m'][0],.03)
            self.assertIn(str(root/'simulation/configs/component-layout-example.json'),report['source_manifest'])
            second=subprocess.run(command,cwd=root,capture_output=True,text=True,timeout=15)
            self.assertNotEqual(second.returncode,0)
            self.assertEqual(raw,(output/'summary.json').read_bytes())

    def test_actual_cli_rejects_bad_input_without_output(self):
        root=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            source=Path(directory)/'bad.json'; source.write_text('{"schema":1,"schema":2}')
            output=Path(directory)/'audit'
            result=subprocess.run([sys.executable,str(root/'scripts/audit_component_layout.py'),'--input',str(source),'--output',str(output)],cwd=root,capture_output=True,text=True,timeout=15)
            self.assertNotEqual(result.returncode,0)
            self.assertFalse(output.exists())


if __name__=='__main__': unittest.main()
