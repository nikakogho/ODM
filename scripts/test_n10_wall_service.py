"""Thermal-service wrapper must restore hooks and preserve a failed mission."""
import json,tempfile,unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from work import n10_wall_service as service


class Tests(unittest.TestCase):
    def data(self):
        p=service.screen.parameters(service.screen.CASES[5])
        return (SimpleNamespace(caliper_bank=p),None,None,(),None)

    def test_exception_restores_all_process_hooks(self):
        fixture,sources,guard=service.act.bank_fixture,service.cycle.sources,service.cycle.core.guards.release_ready
        with tempfile.TemporaryDirectory() as tmp,patch.object(service,'fixture',return_value=self.data()),patch.object(service.cycle,'run',side_effect=RuntimeError('deliberate failure')):
            with self.assertRaisesRegex(RuntimeError,'deliberate failure'):
                service.run(Path(tmp)/'result','medium_throttled',1e-7,release_probe=True)
        self.assertIs(service.act.bank_fixture,fixture);self.assertIs(service.cycle.sources,sources)
        self.assertIs(service.cycle.core.guards.release_ready,guard)

    def test_probe_does_not_turn_deliberate_stop_into_mission_pass(self):
        data=self.data();p=data[0].caliper_bank;y=service.screen.bank.initial(p,[0.]*4)
        original=service.cycle.core.guards.release_ready
        def fake_run(checkpoint,output,**kw):
            output.mkdir()
            try:service.cycle.core.guards.release_ready(None,None)
            except RuntimeError as error:failure=repr(error)
            return dict(passed=False,failure=failure,frames=[dict(bank_state=y,bank=dict(wall_temperature_K=[298.15]*2))],samples=[])
        with tempfile.TemporaryDirectory() as tmp,patch.object(service,'fixture',return_value=data),patch.object(service.cycle,'run',side_effect=fake_run),patch.object(service.cycle.core.guards,'release_ready',return_value=dict(passed=False,checks=dict(release_pressure=False))) as guard:
            r=service.run(Path(tmp)/'result','medium_throttled',1e-7,release_probe=True)
            self.assertIs(service.cycle.core.guards.release_ready,guard)
            guard.assert_called_once_with(None,None)
            self.assertFalse(r['passed']);self.assertFalse(r['release_probe_guard']['passed'])
            self.assertIn('Declared release-probe endpoint',r['failure'])
            self.assertFalse(r['hardware_qualified'])
        self.assertIs(service.cycle.core.guards.release_ready,original)

    def test_real_completed_scalar_observations_finish_reporting_and_gate_hot_bodies(self):
        original=json.loads(Path('work/n10-bank-service-normal-v1/summary.json').read_bytes())
        p=self.data()[0].caliper_bank
        p=replace(p,bodies=service.cycle.core.d.bank_law.body_port.Parameters((99.6,)*4,(0.,)*4))
        data=(SimpleNamespace(caliper_bank=p),None,None,(),None)
        # Retain the real observation schema. The body temperatures are a
        # deliberate acceptance-test mutation, not a simulated hot trajectory.
        for row in original['frames']+original['samples']:
            row['bank']['wall_temperature_K']=[298.15]*2
            row['bank']['caliper_body_temperature_K']=[400.,298.15,298.15,298.15]
        def fake_run(checkpoint,output,**kw):output.mkdir();return original
        with tempfile.TemporaryDirectory() as tmp,patch.object(service,'fixture',return_value=data),patch.object(service.cycle,'run',side_effect=fake_run):
            output=Path(tmp)/'result'
            result=service.run(output,'medium_throttled',1e-7,body_capacity_J_K=99.6)
            self.assertTrue(result['sampled_release_window']['passed'])
            self.assertFalse(result['checks']['conservative_caliper_body_temperature'])
            self.assertFalse(result['passed'])
            self.assertEqual(json.loads((output/'summary.json').read_bytes())['maximum_sampled_caliper_body_K'],[400.,298.15,298.15,298.15])


if __name__=='__main__':unittest.main()
