import copy
from dataclasses import replace
import json
import subprocess
import sys
import tempfile
from pathlib import Path
import unittest
import numpy as np
from scripts import receiver_initial_state as initial, receiver_design_inputs as inputs


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root=Path(__file__).resolve().parents[1]
        cls.model,_=inputs.parse((root/'work/r30-receiver-design-v1/design.json').read_bytes())
        cls.original=np.array(json.loads((root/'work/r24-person-receiver-stop-v1/16-1e-08.json').read_text())['initial'])
        cls.values=initial.describe(cls.model,cls.original)

    def test_exact_reference_roundtrip_without_fixture(self):
        y,report=initial.build(self.model,self.values)
        np.testing.assert_array_equal(y,self.original)
        self.assertFalse(report['equilibrium_solved']); self.assertFalse(report['model_changed'])

    def test_input_and_output_mutations_do_not_alias(self):
        doc=copy.deepcopy(self.values); before=copy.deepcopy(doc)
        y,_=initial.build(self.model,doc);y[0]+=1.
        self.assertEqual(doc,before)

    def test_translated_geometry_is_accepted_without_refitting(self):
        doc=copy.deepcopy(self.values); delta=np.array((1.,2.,3.))
        doc['equipment_q'][:3]=(np.array(doc['equipment_q'][:3])+delta).tolist()
        doc['terminal_position_m']=(np.array(doc['terminal_position_m'])+delta).tolist()
        doc['person_q'][:3]=(np.array(doc['person_q'][:3])+delta).tolist()
        model=replace(self.model,anchor=tuple(map(float,np.array(self.model.anchor)+delta)))
        y,_=initial.build(model,doc)
        np.testing.assert_allclose(y[:3]-self.original[:3],delta)
        self.assertEqual(model.base.straps,self.model.base.straps)

    def test_edited_mass_and_inertia_do_not_force_the_old_fixture(self):
        base=self.model.base; mech=base.drive.mechanical
        changed=replace(mech.carrier,dry_mass=35.,dry_inertia=(1.5,1.5,2.4))
        model=replace(self.model,base=replace(base,drive=replace(base.drive,mechanical=replace(mech,carrier=changed))))
        y,report=initial.build(model,self.values)
        np.testing.assert_array_equal(y,self.original)
        self.assertFalse(report['equilibrium_solved'])
        self.assertEqual(model.base.drive.mechanical.carrier.dry_mass,35.)

    def test_nonzero_rates_are_kept_not_called_equilibrium(self):
        doc=copy.deepcopy(self.values); doc['person_v'][0]=.2;doc['equipment_v'][0]=-.1
        y,report=initial.build(self.model,doc)
        self.assertEqual(y[self.model.base.drive_size+self.model.base.person.size],.2)
        self.assertEqual(y[9],-.1);self.assertFalse(report['equilibrium_solved'])

    def test_shape_unknown_fields_and_closure_refusal(self):
        for case in ('extra','missing','cells','person','closure'):
            doc=copy.deepcopy(self.values)
            if case=='extra':doc['time']=1.
            if case=='missing':doc.pop('ocv_V')
            if case=='cells':doc['cable_gradients'].pop()
            if case=='person':doc['person_q'].pop()
            if case=='closure':doc['terminal_position_m'][0]+=.01
            with self.subTest(case=case),self.assertRaises(ValueError):initial.build(self.model,doc)

    def test_invalid_domains_are_refused(self):
        for case in ('nan','bool','heat','bus','ocv','length','rotation','zero_gradient'):
            doc=copy.deepcopy(self.values)
            if case=='nan':doc['current_A']=float('nan')
            if case=='bool':doc['bus_V']=True
            if case=='heat':doc['drive_heat_J'][0]=-1.
            if case=='bus':doc['bus_V']=0.
            if case=='ocv':doc['ocv_V']=1000.
            if case=='length':doc['equipment_q'][6]=0.
            if case=='rotation':doc['equipment_q'][3]=4.
            if case=='zero_gradient':doc['cable_gradients'][0]=[0.,0.,0.]
            with self.subTest(case=case),self.assertRaises(ValueError):initial.build(self.model,doc)

    def test_rotated_scene_closes_in_actual_three_dimensions(self):
        doc=copy.deepcopy(self.values);r=np.array(((0.,-1.,0.),(1.,0.,0.),(0.,0.,1.)))
        doc['equipment_q'][:3]=(r@doc['equipment_q'][:3]).tolist()
        doc['equipment_q'][3:6]=[0.,0.,np.pi/2]
        doc['terminal_position_m']=(r@doc['terminal_position_m']).tolist()
        doc['cable_gradients']=(np.array(doc['cable_gradients'])@r.T).tolist()
        doc['person_q'][:3]=(r@doc['person_q'][:3]).tolist()
        doc['person_q'][3:]=[0.,0.,np.pi/2]*len(self.model.base.person.segments)
        _,report=initial.build(self.model,doc)
        self.assertLess(report['cable_closure_m'],1e-12)
        # A kinematic rotation alone does not claim rotated force equilibrium.
        self.assertFalse(report['equilibrium_solved'])

    def test_segment_count_is_model_owned_not_fixed_at_two(self):
        person=replace(self.model.base.person,segments=self.model.base.person.segments[:1])
        model=replace(self.model,base=replace(self.model.base,person=person))
        doc=copy.deepcopy(self.values);doc['person_q']=doc['person_q'][:6];doc['person_v']=doc['person_v'][:6]
        state,_=initial.build(model,doc)
        self.assertEqual(len(state),model.size)
        self.assertEqual(initial.describe(model,state),doc)

    def document(self):
        return dict(schema='fresh-receiver-state-v1',name='Synthetic parser test',units='SI-radians',
                    values=copy.deepcopy(self.values),
                    provenance={key:dict(status='assumed',source='Synthetic test, not measured') for key in (*initial.FIELDS,'command')},
                    command=dict(duty=0.,capacities_Nm=[150.,0.],connected=True,isolated=False,dump=False))

    def test_provenance_document_preserves_state_and_command(self):
        doc=self.document();state,_,restored=initial.parse(json.dumps(doc).encode(),self.model)
        self.assertEqual(doc,restored);np.testing.assert_array_equal(state,self.original)

    def test_state_document_and_command_refusals(self):
        for case in ('schema','time','units','missing_provenance','blank_source','capacity','duty','topology'):
            doc=self.document()
            if case=='schema':doc['schema']='continuation'
            if case=='time':doc['time']=1.
            if case=='units':doc['units']='mm'
            if case=='missing_provenance':doc['provenance'].pop('equipment_q')
            if case=='blank_source':doc['provenance']['command']['source']=' '
            if case=='capacity':doc['command']['capacities_Nm']=[-1.,0.]
            if case=='duty':doc['command']['duty']=2.
            if case=='topology':doc['command']['connected']=1
            with self.subTest(case=case),self.assertRaises(ValueError):initial.parse(json.dumps(doc).encode(),self.model)

    def test_actual_exporter_uses_initial_not_evolved_endpoint(self):
        root=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            output=Path(directory)/'inputs'
            command=[sys.executable,str(root/'scripts/export_receiver_initial_reference.py'),
                     '--design',str(root/'work/r30-receiver-design-v1/design.json'),
                     '--origin',str(root/'work/r24-person-receiver-stop-v1/16-1e-08.json'),'--output',str(output)]
            run=subprocess.run(command,cwd=root,capture_output=True,text=True,timeout=15)
            self.assertEqual(run.returncode,0,run.stderr)
            raw=(output/'initial.json').read_bytes();state,_,doc=initial.parse(raw,self.model)
            np.testing.assert_array_equal(state,self.original)
            self.assertEqual(doc['command']['capacities_Nm'],[150.,0.])
            audit=Path(directory)/'audit'
            checked=subprocess.run([sys.executable,str(root/'scripts/audit_receiver_initial_state.py'),
                '--design',str(root/'work/r30-receiver-design-v1/design.json'),'--input',str(output/'initial.json'),
                '--output',str(audit)],cwd=root,capture_output=True,text=True,timeout=45)
            self.assertEqual(checked.returncode,0,checked.stderr)
            result=json.loads((audit/'summary.json').read_text())
            self.assertTrue(result['audit_completed'])
            np.testing.assert_array_equal(result['physical'],self.original)
            self.assertLess(abs(result['current_derivative_A_s']),1e-9)
            self.assertGreater(abs(result['equipment_acceleration_coordinates'][1]),1e-6)
            again=subprocess.run(command,cwd=root,capture_output=True,text=True,timeout=15)
            self.assertNotEqual(again.returncode,0)
            self.assertEqual(raw,(output/'initial.json').read_bytes())


if __name__=='__main__':unittest.main()
