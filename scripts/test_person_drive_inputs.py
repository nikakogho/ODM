import unittest,json
from copy import deepcopy
from scripts import person_drive_inputs as inputs
from scripts.test_carrier_person_join import model


class PersonInputTests(unittest.TestCase):
    def document(self):
        return inputs.document(model(),'editable software fixture',{k:dict(status='assumed',source='Test only, not a measured part') for k in inputs.SECTIONS})

    def parse(self,doc):return inputs.parse(json.dumps(doc).encode())[0]

    def test_exact_roundtrip_and_changed_geometry_is_real_input(self):
        doc=self.document();m=self.parse(doc);self.assertEqual(m,model())
        doc['model']['straps'][0]['chassis_point']=(.2,.01,.04)
        changed=self.parse(doc);self.assertEqual(changed.straps[0].chassis_point,(.2,.01,.04));self.assertNotEqual(changed,m)
        doc['model']['drive']['gear']['ratio']=16.
        self.assertEqual(self.parse(doc).drive.gear.ratio,16.)

    def test_no_defaults_missing_fields_or_unknown_schema(self):
        for kind in ('missing','extra','schema','units','provenance'):
            doc=self.document()
            if kind=='missing':del doc['model']['person']['segments'][0]['inertia']
            if kind=='extra':doc['model']['free_mass']=0
            if kind=='schema':doc['schema']='articulated-model-v2'
            if kind=='units':doc['units']='mm-degrees'
            if kind=='provenance':doc['provenance']['person']['source']=''
            with self.subTest(kind=kind),self.assertRaises(ValueError):self.parse(doc)

    def test_duplicate_keys_nonfinite_and_wrong_shared_gravity_rejected(self):
        with self.assertRaises(ValueError):inputs.parse(b'{"schema":1,"schema":2}')
        doc=self.document();doc['model']['drive']['mechanical']['carrier']['dry_mass']=float('nan')
        with self.assertRaises(ValueError):self.parse(doc)
        doc=self.document();doc['model']['person']['gravity']=[0,-9.81,0]
        with self.assertRaises(ValueError):self.parse(doc)

    def test_no_hidden_person_mass_in_equipment(self):
        doc=self.document();doc['model']['drive']['mechanical']['carrier']['person_mass']=120.
        with self.assertRaises(ValueError):self.parse(doc)


if __name__=='__main__':unittest.main()
