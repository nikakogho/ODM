import copy,json
from pathlib import Path
from dataclasses import replace
import unittest
from scripts import compare_explicit_receiver_mesh as audit


class Tests(unittest.TestCase):
    def setUp(self):
        root=Path(__file__).resolve().parents[1]/'work/r30-initial-parameter-checks-v4'
        d=json.loads((root/'tilted_equipment_compact-design.json').read_text())
        v=json.loads((root/'tilted_equipment_compact-initial.json').read_text())
        fd,fv,_=audit.affine.refine(d,v,32)
        self.models=[audit.inputs.parse(audit.artifact_json.dumps(doc).encode())[0] for doc in (d,fd)]
        self.states=[audit.initial.parse(audit.artifact_json.dumps(doc).encode(),m)[0] for doc,m in zip((v,fv),self.models)]

    def test_same_affine_problem(self):
        self.assertTrue(audit.same_initial_problem(self.models[0],self.states[0],self.models[1],self.states[1]))

    def test_receiver_change_refused(self):
        changed=replace(self.models[1],stiffness=(1.,2.,3.))
        with self.assertRaises(ValueError):audit.same_initial_problem(self.models[0],self.states[0],changed,self.states[1])

    def test_changed_noncable_state_refused(self):
        state=self.states[1].copy();state[self.models[1].base.drive_size]+=.01
        with self.assertRaises(ValueError):audit.same_initial_problem(self.models[0],self.states[0],self.models[1],state)

    def test_changed_cable_field_with_same_closure_refused(self):
        state=self.states[1].copy();state[25]+=.00001;state[28]-=.00001
        with self.assertRaises(ValueError):audit.same_initial_problem(self.models[0],self.states[0],self.models[1],state)


if __name__=='__main__':unittest.main()
