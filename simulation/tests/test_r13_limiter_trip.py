from dataclasses import replace
import json
import unittest
from simulation.tests.test_r13_drive_world import fixture
from simulation.src.odm_sim import r13_drive_world as m


def prepared(angle=.2):
    model,s=fixture(1e-5)
    model=replace(model,limiter_behavior='disconnecting',mechanical=replace(model.mechanical,connectors=()))
    physical=replace(s.mechanical,rotor_angles=(angle,0.,0.,0.),rotor_speeds=(0.,)*4,cable=replace(s.mechanical.cable,b=.2))
    s=replace(s,mechanical=physical,electrical=replace(s.electrical,current=0.))
    return model,s


class LimiterTripTests(unittest.TestCase):
    def test_mechanical_overload_disconnects_without_control_power(self):
        model,s=prepared(); initial=m.accounted(model,s)
        s=m.step(model,s,m.Command(control_power=False,brake=1.))
        self.assertTrue(s.limiter_tripped); self.assertEqual(s.limiter_trip_time,0.)
        self.assertEqual(s.contact_heat[1],0.)
        self.assertGreater(s.mechanical.rotor_speeds[2],s.mechanical.rotor_speeds[3]+1e-5)
        self.assertLess(abs(m.accounted(model,s)-initial),1e-6)

    def test_latch_survives_commands_and_restart(self):
        model,s=prepared(); s=m.step(model,s,m.Command(brake=1.))
        restored=m.restore(model,json.loads(json.dumps(m.snapshot(model,s))))
        for enabled in (False,True,False,True):
            command=m.Command(limiter=enabled,brake=1.)
            s=m.step(model,s,command); restored=m.step(model,restored,command)
            self.assertEqual(s,restored); self.assertTrue(s.limiter_tripped); self.assertEqual(s.contact_heat[1],0.)

    def test_below_threshold_remains_engaged(self):
        model,s=prepared(.04)
        for _ in range(10): s=m.step(model,s,m.Command(brake=1.))
        self.assertFalse(s.limiter_tripped)
        self.assertLess(max(abs(w) for w in s.mechanical.rotor_speeds[1:]),1e-12)

    def test_open_clutch_does_not_transmit_gear_overload(self):
        model,s=prepared()
        s=m.step(model,s,m.Command(clutch=False,brake=1.))
        self.assertFalse(s.limiter_tripped)


if __name__=='__main__': unittest.main()
