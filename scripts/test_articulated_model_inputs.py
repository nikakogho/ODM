import copy,json,unittest
from dataclasses import replace
from scripts import articulated_model_inputs as inputs,test_body_environment_join as fixture,body_winding_join as b,body_surface_contact as contact


class InputTests(unittest.TestCase):
    def document(self):
        m=fixture.EnvironmentJoinTests().model();provenance={key:dict(status='assumed',source='Synthetic regression fixture, not measured') for key in inputs.SECTIONS}
        return m,inputs.document(m,'test',provenance)

    def test_exact_roundtrip_and_editable_segment_count(self):
        m,doc=self.document();restored,_=inputs.parse(inputs.common.canonical(doc).encode());self.assertEqual(restored,m)
        doc['model']['mechanical']['person']['segments']=doc['model']['mechanical']['person']['segments'][:1];doc['model']['mechanical']['straps']=doc['model']['mechanical']['straps'][:1]
        parsed,_=inputs.parse(inputs.common.canonical(doc).encode());self.assertEqual(len(parsed.mechanical.person.segments),1)

    def test_contacts_routes_and_dimensions_roundtrip(self):
        m,doc=self.document();mm=replace(m.mechanical,contacts=(contact.Contact(0,(.2,.2,.2),(0.,1.,0.),-1.,100.,2.,.01),),routed_straps=(b.RoutedStrap((.3,0.,0.),0,(-.3,0.,0.),.8,100.,radius=.2),))
        model=replace(m,mechanical=mm);record=inputs.document(model,'geometry',doc['provenance']);parsed,_=inputs.parse(inputs.common.canonical(record).encode());self.assertEqual(parsed,model)

    def test_missing_unknown_forged_and_inconsistent_inputs_rejected(self):
        m,doc=self.document()
        mutations=(lambda x:x.update(units='millimetres'),lambda x:x['model']['mechanical']['mechanical'].pop('ea'),lambda x:x['model']['mechanical'].update(hidden_mass=1.),lambda x:x['provenance'].pop('straps'),lambda x:x['provenance']['person'].update(source=''),lambda x:x['model']['mechanical']['cable_environment']['mechanical'].update(ea=99.),lambda x:x['model']['mechanical']['person']['segments'][0].update(mass=True))
        for mutate in mutations:
            clone=copy.deepcopy(doc);mutate(clone)
            with self.assertRaises(ValueError):inputs.parse(inputs.common.canonical(clone).encode())
        with self.assertRaises(ValueError):inputs.parse(b'{"schema":1,"schema":2}')
        with self.assertRaises(ValueError):inputs.parse(b'{"number":NaN}')


if __name__=='__main__':unittest.main()
