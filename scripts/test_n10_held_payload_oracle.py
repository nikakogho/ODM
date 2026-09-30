import math
import unittest
from scripts.n10_held_payload_oracle import trajectory


class HeldOracle(unittest.TestCase):
    def args(self):return dict(mass=10.,density=0.,length=1.,ea=100.,gravity=10.,outlet=0.,x0=2.1,v0=0.,dt=0.)

    def test_initial_period_and_quarter_cycle(self):
        args=self.args();initial=trajectory(**args)
        self.assertAlmostEqual(initial['position'],2.1);self.assertEqual(initial['velocity'],0.)
        period=1/initial['frequency_Hz'];args['dt']=period
        self.assertAlmostEqual(trajectory(**args)['position'],2.1)
        args['dt']=period/4;quarter=trajectory(**args)
        self.assertAlmostEqual(quarter['position'],2.);self.assertAlmostEqual(quarter['velocity'],-.1*math.sqrt(10.))

    def test_distributed_mass_and_gravity_differ(self):
        args=self.args();args.update(density=3.,x0=2.15)
        result=trajectory(**args);self.assertEqual(result['effective_inertia_kg'],11.)
        self.assertAlmostEqual(result['amplitude_m'],0.)

    def test_slack_and_invalid_inputs_rejected(self):
        args=self.args();args['x0']=.5
        with self.assertRaises(ValueError):trajectory(**args)
        args=self.args();args['ea']=float('nan')
        with self.assertRaises(ValueError):trajectory(**args)


if __name__=='__main__':unittest.main()
