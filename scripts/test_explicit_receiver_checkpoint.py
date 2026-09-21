import copy
import json
from pathlib import Path
import unittest
import subprocess
import sys
import tempfile
import numpy as np
from scripts import explicit_receiver_checkpoint as cp


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root=Path(__file__).resolve().parents[1]
        cls.design=json.loads((root/'work/r30-initial-parameter-checks-v4/tilted_equipment_compact-design.json').read_text())
        cls.doc=json.loads((root/'work/r30-initial-parameter-checks-v4/tilted_equipment_compact-initial.json').read_text())
        model,_=cp.inputs.parse(cp.canonical(cls.design).encode())
        y,_,_=cp.initial.parse(cp.canonical(cls.doc).encode(),model)
        command=cls.doc['command']
        cls.reference=cp.initial.receiver.evaluate(model,y,float(command['duty']),tuple(command['capacities_Nm']))[1]['accounted']
        cls.state=cp.motion.State(tuple(map(float,y)))
        cls.packet=cp.pack(cls.design,cls.doc,cls.state,dict(method='Radau',tolerance=1e-8,maximum_step_s=.00005),cls.reference)

    def test_exact_initial_roundtrip(self):
        model,state,doc,settings,reference,_=cp.unpack(cp.canonical(self.packet).encode())
        self.assertEqual(state,self.state);self.assertEqual(doc,self.doc);self.assertEqual(reference,self.reference)
        self.assertEqual(settings['method'],'Radau');self.assertEqual(len(state.physical),model.size)

    def test_digest_corruption_and_duplicate_keys_refused(self):
        broken=copy.deepcopy(self.packet);broken['payload']['state']['time']=1.
        for raw in (cp.canonical(broken).encode(),b'{"payload":{},"payload":{},"sha256":"a"}'):
            with self.assertRaises(ValueError):cp.unpack(raw)

    def test_resigned_source_runtime_and_backend_drift_refused(self):
        for case in ('source','runtime','backend','settings'):
            packet=copy.deepcopy(self.packet);payload=packet['payload']
            if case=='source':payload['sources']['scripts/explicit_receiver_checkpoint.py']='0'*64
            if case=='runtime':payload['runtime']['python']='0.0'
            if case=='backend':payload['backend']='unverified'
            if case=='settings':payload['settings']['method']='Euler'
            packet['sha256']=cp.digest(payload)
            with self.subTest(case=case),self.assertRaises(ValueError):cp.unpack(cp.canonical(packet).encode())

    def test_resigned_energy_state_and_clock_inconsistency_refused(self):
        for case in ('energy','heat','clock','ledger','shape','bool'):
            packet=copy.deepcopy(self.packet);payload=packet['payload'];state=payload['state']
            if case=='energy':payload['energy_reference_J']+=1.
            if case=='heat':state['physical'][-1]=-1.
            if case=='clock':state['time']=.001
            if case=='ledger':state['projection_work']=1.
            if case=='shape':state['physical'].pop()
            if case=='bool':state['physical'][0]=True
            packet['sha256']=cp.digest(payload)
            with self.subTest(case=case),self.assertRaises(ValueError):cp.unpack(cp.canonical(packet).encode())

    def test_typed_event_history_roundtrip_and_discontinuous_modes_refused(self):
        raw=dict(physical=list(self.state.physical),time=.001,modes=[0,2],numerical_defect=.02,projection_work=.001,
            events=[dict(time=.0005,kind='zero_slip',ports=[0],before=[-1,2],after=[0,2],projection_work=.001,capacities=[150.,0.])])
        state=cp.state_from(raw)
        self.assertEqual(state.time,.001);self.assertEqual(state.numerical_defect,.02)
        self.assertEqual(state.events[0]['ports'],(0,));self.assertEqual(state.events[0]['capacities'],(150.,0.))
        # Synthetic metadata-only contract oracle, not a claimed trajectory.
        raw['modes']=[1,2]
        with self.assertRaises(ValueError):cp.state_from(raw)

    def test_bad_input_size_type_and_event_ledger_refused(self):
        for raw in (b' '*16777217,b'\xff','not bytes'):
            with self.assertRaises(ValueError):cp.unpack(raw)
        state=copy.deepcopy(self.packet['payload']['state']);state['projection_work']=.1
        with self.assertRaises(ValueError):cp.state_from(state)

    def test_worker_argument_contract_refused_before_output(self):
        root=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            output=Path(directory)/'output'
            for args in (['prepare'],['resume'],['prepare','--prepared','missing'],
                         ['resume','--prepared','missing','--design','missing']):
                result=subprocess.run([sys.executable,str(root/'scripts/run_explicit_receiver_restart.py'),
                    *args,'--output',str(output)],cwd=root,capture_output=True,text=True,timeout=20)
                self.assertNotEqual(result.returncode,0)
                self.assertIn('requires',result.stderr)
                self.assertFalse(output.exists())

    def test_worker_preserves_existing_evidence(self):
        root=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            marker=Path(directory)/'keep.txt';marker.write_text('existing evidence')
            result=subprocess.run([sys.executable,str(root/'scripts/run_explicit_receiver_restart.py'),
                'resume','--prepared','missing','--output',directory],cwd=root,capture_output=True,text=True,timeout=20)
            self.assertNotEqual(result.returncode,0)
            self.assertIn('Fresh output required',result.stderr)
            self.assertEqual(marker.read_text(),'existing evidence')


if __name__=='__main__':unittest.main()
