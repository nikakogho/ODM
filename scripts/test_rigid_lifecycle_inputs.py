import unittest,copy
from scripts import rigid_lifecycle_inputs as inputs,make_alignment_lifecycle_inputs as fixture


class RigidInputTests(unittest.TestCase):
    def test_v2_explicit_body_hold_contract(self):
        doc=fixture.create();doc.update(schema='rigid-lifecycle-v2',body_hold=dict(maximum_linear_speed=.05,maximum_angular_speed=.05,maximum_age=.002))
        self.assertEqual(inputs.contract.canonical(inputs.parse(inputs.contract.canonical(doc).encode())[-1]),inputs.contract.canonical(doc))
        for mutate in (lambda x:x.pop('body_hold'),lambda x:x['body_hold'].update(maximum_age=-1),lambda x:x['body_hold'].update(hidden=True),lambda x:x.update(schema='rigid-lifecycle-v1')):
            bad=copy.deepcopy(doc);mutate(bad)
            with self.assertRaises(ValueError):inputs.parse(inputs.contract.canonical(bad).encode())

    def test_exact_roundtrip_and_named_observation(self):
        for aligned in (False,True):
            doc=fixture.create(aligned);m,env,receiver,state,clock,tolerances,parsed=inputs.parse(inputs.contract.canonical(doc).encode());self.assertEqual(inputs.contract.canonical(parsed),inputs.contract.canonical(doc));self.assertEqual(doc['observer'],'constitutive' if aligned else 'elastic');self.assertEqual(env.mechanical,m.mechanical)

    def test_missing_input_and_semantic_corruption_rejected(self):
        doc=fixture.create()
        for mutate in (lambda x:x.pop('observer'),lambda x:x.update(observer='load-cell'),lambda x:x['initial_state'].update(time=1.),lambda x:x['environment']['mechanical'].update(ea=1.),lambda x:x['model']['mechanical'].pop('core_radius'),lambda x:x.update(duration=float('nan'))):
            bad=copy.deepcopy(doc);mutate(bad)
            with self.assertRaises(ValueError):inputs.parse(inputs.contract.canonical(bad).encode())


if __name__=='__main__':unittest.main()
