import unittest
from simulation.src.odm_sim import r08_circuit as m


class CircuitTests(unittest.TestCase):
    def test_motoring_balance(self):
        c=m.Circuit(); s=m.State(); initial=m.accounted(c,s)
        for _ in range(1000): s=m.step(c,s,.2,.1,.0001)
        self.assertGreater(s.omega,0); self.assertGreater(s.motor_heat,0)
        self.assertLess(abs(m.accounted(c,s)-initial),1e-6)

    def test_contactor_open_keeps_bus_energy(self):
        c=m.Circuit(); s=m.State()
        t=m.step(c,s,0,0,.0001,contactor=False)
        self.assertEqual(t.bus,s.bus); self.assertEqual(t.ocv,s.ocv)

    def test_passive_rectifier_regeneration(self):
        c=m.Circuit(); s=m.State(omega=1000); initial=m.accounted(c,s)
        for _ in range(100): s=m.step(c,s,0,0,.0001,contactor=False,control_power=False)
        self.assertGreater(s.bus,50); self.assertLess(s.current,0); self.assertLess(s.omega,1000)
        self.assertLess(abs(m.accounted(c,s)-initial),1e-6)

    def test_inductor_isolation_energy_not_deleted(self):
        c=m.Circuit(); s=m.State(current=10); initial=m.accounted(c,s)
        for _ in range(100): s=m.step(c,s,0,0,.0001,contactor=False,motor_isolated=True)
        self.assertGreater(s.snubber_heat,0)
        self.assertLess(abs(m.accounted(c,s)-initial),1e-6)

    def test_bms_trip_and_dump(self):
        c=m.Circuit(); s=m.State(bus=60,ocv=50); initial=m.accounted(c,s)
        t=m.step(c,s,0,0,.0001)
        self.assertTrue(t.bms_open); self.assertEqual(t.ocv,50); self.assertGreater(t.dump_heat,0)
        self.assertLess(abs(m.accounted(c,t)-initial),1e-6)

    def test_no_passive_generation_below_back_emf(self):
        c=m.Circuit(); s=m.State(omega=100)
        t=m.step(c,s,0,0,.0001,control_power=False,contactor=False)
        self.assertEqual(t.current,0); self.assertEqual(t.bus,s.bus)

    def test_bad_voltage_and_time_resolution(self):
        c=m.Circuit()
        with self.assertRaises(m.EnergyError): m.step(c,m.State(bus=100),0,0,.0001)
        with self.assertRaises(m.EnergyError): m.step(c,m.State(),0,0,.01)


if __name__=='__main__': unittest.main()
