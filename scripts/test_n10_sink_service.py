from dataclasses import asdict,replace
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts import run_n10_sink_service as a


class Tests(unittest.TestCase):
    def test_initial_conditions_do_not_reset_mechanics_or_hide_hot_energy(self):
        m,env,normal,fixed,_=a.fixture('healthy');c=m.electrical.gear.circuit
        for name in a.CONDITIONS:
            mm,ee,state,ff,_=a.fixture(name)
            self.assertEqual((m,env,fixed),(mm,ee,ff))
            self.assertEqual(state.drive.q,normal.drive.q);self.assertEqual(state.drive.v,normal.drive.v)
            self.assertEqual(state.drive.pneumatic_state,normal.drive.pneumatic_state)
            self.assertFalse(state.drive.bms_open)
            self.assertEqual(state.drive.circuit[0],0.)
            self.assertEqual(state.drive.circuit[1:3],(50.,50.) if name=='healthy' else (c.full_voltage,c.full_voltage))
            if name=='full_hot_dump':
                self.assertTrue(state.drive.dump_state.thermal_tripped)
                temp=a.core.d.thermal_law.temperatures(m.thermal,state.drive.thermal_energy)
                self.assertEqual(temp[3],m.thermal.shutdown_K[3]+10.)
                full=a.fixture('full_battery')[2]
                # Common ledger excludes the constant initial thermal offset;
                # it counts generated heat once. The service report adds the
                # initial offset once, not the current thermal store again.
                self.assertEqual(a.core.h.accounted(m,state),a.core.h.accounted(m,full))
                self.assertEqual(a.thermal_offset(m,state),42750.)
                self.assertEqual(a.thermal_offset(m,full),0.)
                later=replace(state,drive=replace(state.drive,thermal_energy=tuple(0. for _ in range(9)),thermal_export=state.drive.thermal_energy))
                self.assertEqual(a.thermal_offset(m,later),42750.)
            self.assertEqual(state.drive.dump_state.fault,'open' if name=='full_open_dump' else 'none')
        with self.assertRaises(ValueError):a.fixture('undeclared')

    def test_invalid_campaign_rejected_before_output(self):
        with tempfile.TemporaryDirectory() as root:
            for kw in ({'end_s':.015},{'end_s':4.01},{'tolerance':1e-5},{'condition':'made-up'},{'budget_s':0.}):
                out=Path(root)/'invalid'
                with self.assertRaises(ValueError):a.run(out,**kw)
                self.assertFalse(out.exists())

    def test_initial_checkpoint_roundtrip_each_condition(self):
        for condition in a.CONDITIONS:
            m,e,s,f,_=a.fixture(condition)
            commands=[dict(time=0.,request=0.,clutch_capacity=120.,brake_capacity=None,isolated=False,pneumatic_control=asdict(s.drive.pneumatic_control),dump_fault=s.drive.dump_state.fault,inverter_powered=True)]
            blob=a.core.restart.pack(m,e,s,commands,dt=1e-6,energy_reference=a.core.h.accounted(m,s))
            mm,ee,ss,*_=a.core.restart.unpack(a.core.restart.canonical(blob))
            self.assertEqual((m,e,s),(mm,ee,ss))

    def test_short_real_trace_never_claims_mission_completion(self):
        original=a.fixture
        def reference_fixture(condition):
            m,e,s,f,w=original(condition)
            return replace(m,numerical_backend='reference'),e,s,f,w
        with tempfile.TemporaryDirectory() as root,patch.object(a,'fixture',reference_fixture):
            out=Path(root)/'short';report=a.run(out,end_s=.01,condition='full_hot_dump')
            saved=json.loads((out/'summary.json').read_bytes())
            checkpoint=json.loads((out/'initial.json').read_bytes())
        self.assertIsNone(report['failure']);self.assertFalse(report['passed'])
        self.assertFalse(report['checks']['completed']);self.assertTrue(report['checks']['complete_samples'])
        self.assertEqual(len(report['samples']),2)
        self.assertEqual(saved['initial_thermal_offset_J'],42750.)
        self.assertEqual(checkpoint['initial_thermal_offset_J'],42750.)
        self.assertEqual(checkpoint['physical_energy_reference_J'],saved['initial_accounted_energy_J'])
        self.assertAlmostEqual(checkpoint['runtime']['payload']['energy_reference']+42750.,checkpoint['physical_energy_reference_J'],delta=1e-9)
        self.assertLess(max(abs(r['energy_error_J']) for r in report['samples']),1e-5)


if __name__=='__main__':unittest.main()
