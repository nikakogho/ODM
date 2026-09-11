import unittest
from scripts import unpowered_bridge_circuit as solver


class DiodeCircuitTests(unittest.TestCase):
    def test_ideal_diode_grazing_equilibrium_does_not_create_zero_time_event(self):
        m=solver.geared.Model();c=m.circuit;w=750.;wo=w/m.ratio;torque=-c.viscous*w*m.ratio;load=torque-m.output_viscous*wo
        row=solver.simulate(m,solver.port.Bridge(diode_drop_V=0.),[0.,w,wo,torque/m.mesh_stiffness,c.kt*w,50.],.001,load=load)
        self.assertTrue(row['completed']);self.assertEqual(row['events'],[]);self.assertEqual(row['final_state'][0],0.);self.assertLess(abs(row['energy_error']),1e-6)

    def test_invalid_open_circuit_voltage_rejected(self):
        with self.assertRaises(ValueError):solver.simulate(solver.geared.Model(),solver.port.Bridge(),[0.,0.,0.,0.,50.,100.],.001)

    def test_back_emf_regeneration_stops_at_declared_bus_domain(self):
        row=solver.simulate(solver.geared.Model(),solver.port.Bridge(),[0.,1500.,0.,0.,50.,50.],.05)
        self.assertTrue(row['domain_terminated']);self.assertFalse(row['completed']);self.assertAlmostEqual(row['final_state'][4],80.,places=8);self.assertLess(abs(row['energy_error']),1e-6)

    def test_inductive_energy_returns_to_disconnected_bus(self):
        row=solver.simulate(solver.geared.Model(),solver.port.Bridge(),[-100.,0.,0.,0.,50.,50.],.005)
        self.assertEqual(row['final_state'][0],0.);self.assertGreater(row['final_state'][4],50.);self.assertEqual(row['final_state'][5],50.);self.assertEqual(row['mode'],0);self.assertEqual(len(row['events']),1);self.assertLess(abs(row['energy_error']),1e-6)

    def test_low_speed_blocked_bridge_does_not_short_motor(self):
        row=solver.simulate(solver.geared.Model(),solver.port.Bridge(),[0.,1.,0.,0.,50.,50.],.001)
        self.assertEqual(row['final_state'][0],0.);self.assertEqual(row['events'],[]);self.assertLess(abs(row['energy_error']),1e-6)


if __name__=='__main__':unittest.main()
