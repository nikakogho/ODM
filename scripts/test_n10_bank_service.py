from dataclasses import asdict,replace
import unittest
import numpy as np
from scripts import n10_service_actuation as a,run_n10_sink_service as service,n10_absolute_schedule as timing,n10_service_guards as guards


class Tests(unittest.TestCase):
    def fixture(self):return a.bank_fixture(service.fixture)

    def test_fixture_and_commands_have_only_one_actuation_owner(self):
        m,e,s,fixed,wear=self.fixture()
        self.assertIsNone(m.pneumatic);self.assertIsNone(m.valves);self.assertEqual(m.caliper_bank.friction_coefficient,.35)
        self.assertEqual(m.caliper_bank.supply.count,4);self.assertEqual(wear['calipers'],1)
        self.assertEqual(m.caliper_bank.supply.caliper.parallel_flow_paths,1)
        end=a.release(m,s.drive,True)
        self.assertEqual([c.release for c in end.bank_controls],[True,True,False,False])
        self.assertEqual(end.bank_state,s.drive.bank_state);self.assertEqual(end.circuit,s.drive.circuit)
        self.assertNotIn('pneumatic_control',a.commands(m,end));self.assertTrue(a.powered(m,end))
        controls=list(end.bank_controls);controls[0]=replace(controls[0],powered=False)
        self.assertFalse(a.powered(m,replace(end,bank_controls=tuple(controls))))

    def test_release_needs_each_active_pressure_not_stowed_capacity(self):
        m,e,s,fixed,_=self.fixture();p=m.caliper_bank;g=p.supply.caliper;y=list(s.drive.bank_state)
        for i in p.active_calipers:
            y[7+8*i]=.001;y[6+8*i]=(g.ambient_pressure+620000.)*(g.dead_volume+g.piston_area*.001)/(g.gamma-1)
        s=replace(s,drive=replace(s.drive,bank_state=tuple(y)),modes=(0,2))
        self.assertTrue(guards.release_ready(m,s)['passed'])
        y[14]*=.5
        self.assertFalse(guards.release_ready(m,replace(s,drive=replace(s.drive,bank_state=tuple(y))))['passed'])

    def test_bank_observation_and_exact_restart(self):
        m,e,s,fixed,_=self.fixture();row=service.core.observe(m,s,lambda x:0.)
        self.assertEqual(len(row['bank']['calipers']),4);self.assertNotIn('pneumatic_state',row)
        command=dict(time=0.,request=0.,clutch_capacity=120.,brake_capacity=None,isolated=False,**a.commands(m,s.drive),dump_fault='none',inverter_powered=True)
        r=service.core.restart;r.pack(m,e,s,[command],dt=1e-6,energy_reference=service.core.h.accounted(m,s))

    def test_release_wait_is_owned_and_translates_all_later_phases(self):
        legacy=timing.Schedule(start_s=4.,motion_duration_s=1.5,settle_s=.9)
        bank=replace(legacy,release_wait_s=1.)
        self.assertEqual(bank.release,legacy.release)
        for key in ('motion_start','motion_end','motor_stop','unload_start','isolation_request','end'):
            self.assertAlmostEqual(getattr(bank,key)-getattr(legacy,key),.8)
        self.assertEqual(timing.Schedule(**asdict(bank)),bank)
        np.testing.assert_allclose(bank.target(bank.motion_start+.5,1.,.4),legacy.target(legacy.motion_start+.5,1.,.4),atol=1e-14)
        self.assertAlmostEqual(bank.force(type('S',(),dict(time=bank.release-.1,q=[0.]*6+[1.],v=[0.]*9))(),length=1.,travel=.4,mass=120.,motion_authorized=False,unload_authorized=False),legacy.force(type('S',(),dict(time=legacy.release-.1,q=[0.]*6+[1.],v=[0.]*9))(),length=1.,travel=.4,mass=120.,motion_authorized=False,unload_authorized=False))


if __name__=='__main__':unittest.main()
