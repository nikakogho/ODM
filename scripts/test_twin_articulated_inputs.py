import json,unittest
from scripts import twin_articulated_inputs as inputs,test_twin_articulated_receiver as fixture


class InputTests(unittest.TestCase):
    def document(self):
        m,receivers,s=fixture.ReceiverTests().fixture();commands=[dict(time=0.,requests=[0.,0.],clutch_capacities=[0.,0.],brake_capacities=[0.,0.],isolated=False)]
        return inputs.document(m,receivers,s,commands,1e-5,.0001,'synthetic dual input')

    def test_complete_roundtrip_and_editable_geometry(self):
        doc=self.document();m,receivers,s,again=inputs.parse(inputs.common.canonical(doc).encode())
        self.assertEqual(again,json.loads(inputs.common.canonical(doc)))
        again['model']['mechanical']['cable']['outlets'][0][2]+=.02
        changed,_,_,_=inputs.parse(inputs.common.canonical(again).encode())
        self.assertNotEqual(m.mechanical.cable.outlets,changed.mechanical.cable.outlets)

    def test_unknown_fields_and_duplicate_person_rejected(self):
        doc=json.loads(inputs.common.canonical(self.document()));doc['extra']=1
        with self.assertRaises(ValueError):inputs.parse(inputs.common.canonical(doc).encode())
        del doc['extra'];doc['model']['mechanical']['cable']['mechanical']['person_mass']=120.
        with self.assertRaises(ValueError):inputs.parse(inputs.common.canonical(doc).encode())


if __name__=='__main__':unittest.main()
