from dataclasses import replace
import json
import unittest
from . import contract as c,controller
from simulation.src.odm_sim.r30_winding_inputs import reference


class ContractTests(unittest.TestCase):
    def test_source_inventory_is_not_empty(self):
        self.assertNotEqual(c.source_digest(),c.digest({}))

    def fixture(self):
        w=c.world;e=w.Environment();m=w.drive.Model(w.drive.mechanical.Model(transport='energy_centered'),w.drive.electrical.from_inputs(reference()),'compiled',air=w.drive.air.Air())
        p=controller.Parameters();data=c.inputs(e,m,p,'Provisional numerical fixture; no measured parameters')
        return data,e,m,p,w.initial(e,m),controller.State()

    def test_round_trip_and_continuation_are_exact(self):
        data,e,m,p,s,cs=self.fixture()
        for _ in range(5):s=c.world.step(e,m,s,1e-6)
        _,ee,mm,pp,ss,cc=c.loads(c.dumps(data,s,cs))
        self.assertEqual((e,m,p,s,cs),(ee,mm,pp,ss,cc))
        self.assertEqual(c.world.step(e,m,s,1e-6),c.world.step(ee,mm,ss,1e-6))

    def test_missing_parameter_does_not_use_default(self):
        data,*_=self.fixture();del data['model']['mechanical']['diameter']
        with self.assertRaises(ValueError):c.models(data)

    def test_source_and_content_changes_are_rejected(self):
        data,e,m,p,s,cs=self.fixture();raw=c.dumps(data,s,cs)
        for field in ('source_sha256','payload_sha256'):
            packet=json.loads(raw);packet[field]='0'*64
            with self.assertRaises(ValueError):c.loads(json.dumps(packet).encode())

    def test_capture_and_control_metadata_are_not_optional(self):
        data,e,m,p,s,cs=self.fixture()
        with self.assertRaises(ValueError):c.dumps(data,replace(s,captured=True),cs)
        with self.assertRaises(ValueError):c.dumps(data,s,controller.State(hold_time=0.))

    def test_duplicate_and_nonfinite_json_rejected(self):
        with self.assertRaises(ValueError):c.loads(b'{"x":1,"x":2}')
        with self.assertRaises(ValueError):c.loads(b'{"x":NaN}')


if __name__=='__main__':unittest.main()
