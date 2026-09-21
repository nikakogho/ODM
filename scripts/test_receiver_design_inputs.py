import copy,json,unittest
import numpy as np
from scripts import receiver_design_inputs as inputs,carrier_person_join as person
from scripts.test_carrier_person_join import model


def fixture():
    base=model();nested=inputs.person_inputs.document(base,'receiver base',{k:dict(status='assumed',source='unit-test model') for k in inputs.person_inputs.SECTIONS})
    m=inputs.receiver.Model(base,(1.1,.1,.2));doc=inputs.document(m,nested,'finite receiver',{k:dict(status='assumed',source='design assumption') for k in inputs.FIELDS})
    return m,doc


class ReceiverInputTests(unittest.TestCase):
    def test_exact_complete_roundtrip_and_derivative(self):
        m,doc=fixture();restored,_=inputs.parse(json.dumps(doc).encode());self.assertEqual(m,restored)
        y=np.r_[person.initial(m.base),0.]
        np.testing.assert_array_equal(inputs.receiver.evaluate(m,y)[0],inputs.receiver.evaluate(restored,y)[0])

    def test_edit_changes_actual_force_without_mutating_original(self):
        m,doc=fixture();changed=copy.deepcopy(doc);changed['receiver']['anchor'][0]+=.01
        other,_=inputs.parse(json.dumps(changed).encode());y=np.r_[person.initial(m.base),0.]
        difference=inputs.receiver.receiver(other,y)[0]-inputs.receiver.receiver(m,y)[0]
        np.testing.assert_allclose(difference,(1000.,0.,0.),atol=1e-9);self.assertEqual(doc['receiver']['anchor'],[1.1,.1,.2])

    def test_incomplete_unknown_wrong_units_and_nonfinite_rejected(self):
        _,doc=fixture()
        for field,value in (('units','mm'),('schema','old')):
            bad=copy.deepcopy(doc);bad[field]=value
            with self.assertRaises(ValueError):inputs.parse(json.dumps(bad).encode())
        for change in ('missing','extra','nonfinite','provenance'):
            bad=copy.deepcopy(doc)
            if change=='missing':del bad['receiver']['damping']
            elif change=='extra':bad['receiver']['unmodelled_strength']=1000.
            elif change=='nonfinite':bad['receiver']['anchor'][0]=float('nan')
            else:bad['receiver_provenance']['anchor']['source']=''
            with self.assertRaises(ValueError):inputs.parse(json.dumps(bad).encode())
        raw=json.dumps(doc);duplicate=raw.replace('"units": "SI-radians"','"units": "SI-radians", "units": "mm"',1)
        with self.assertRaises(ValueError):inputs.parse(duplicate.encode())


if __name__=='__main__':unittest.main()
