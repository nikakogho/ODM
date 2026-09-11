import unittest
from scripts.unpowered_bridge_port import Bridge,evaluate,Transition
from simulation.src.odm_sim.r08_circuit import Circuit


class UnpoweredBridgeTests(unittest.TestCase):
    def test_bidirectional_inductive_current_returns_power_to_bus(self):
        c=Circuit()
        for i in (-100.,-1.,1.,100.):
            row=evaluate(Bridge(),c,i,0.,50.);self.assertLess(row['dc_current'],0.);self.assertGreater(row['diode_heat_rate'],0.);self.assertLess(abs(row['power_residual']),1e-10);self.assertLess(i*row['current_rate'],0.)

    def test_zero_current_blocks_until_back_emf_exceeds_clamp(self):
        c=Circuit();self.assertEqual(evaluate(Bridge(),c,0.,0.,50.)['mode'],0)
        row=evaluate(Bridge(),c,0.,60/c.kt,50.);self.assertEqual(row['mode'],-1);self.assertLess(row['current_rate'],0.)
        with self.assertRaises(Transition):evaluate(Bridge(),c,-1.,0.,50.,selected=1)

    def test_diodes_are_not_a_resistive_snubber(self):
        row=evaluate(Bridge(),Circuit(),-100.,0.,50.);self.assertAlmostEqual(row['terminal_voltage'],52.4);self.assertAlmostEqual(row['dc_current'],-100.)


if __name__=='__main__':unittest.main()
