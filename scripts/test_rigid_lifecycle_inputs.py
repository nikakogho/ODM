import unittest,copy
from scripts import rigid_lifecycle_inputs as inputs,make_alignment_lifecycle_inputs as fixture


class RigidInputTests(unittest.TestCase):
    def test_exact_roundtrip_and_named_observation(self):
        for aligned in (False,True):
            doc=fixture.create(aligned);m,env,receiver,state,clock,tolerances,parsed=inputs.parse(inputs.contract.canonical(doc).encode());self.assertEqual(inputs.contract.canonical(parsed),inputs.contract.canonical(doc));self.assertEqual(doc['observer'],'constitutive' if aligned else 'elastic');self.assertEqual(env.mechanical,m.mechanical)

    def test_missing_input_and_semantic_corruption_rejected(self):
        doc=fixture.create()
        for mutate in (lambda x:x.pop('observer'),lambda x:x.update(observer='load-cell'),lambda x:x['initial_state'].update(time=1.),lambda x:x['environment']['mechanical'].update(ea=1.),lambda x:x['model']['mechanical'].pop('core_radius'),lambda x:x.update(duration=float('nan'))):
            bad=copy.deepcopy(doc);mutate(bad)
            with self.assertRaises(ValueError):inputs.parse(inputs.contract.canonical(bad).encode())


if __name__=='__main__':unittest.main()
