import unittest
import numpy as np
from scripts import cable_pickup_oracle as o


class PickupOracleTests(unittest.TestCase):
    def test_independent_jump_and_entropy_conditions(self):
        for left,right in ((1.02,.98),(1.1,.9),(1.001,.8)):
            a,b,s,loss=o.states(left=left,right=right);sa=100*(left-1)
            self.assertAlmostEqual(s*(b[0]-a[0]),-(b[3]-a[3]),places=12)
            self.assertAlmostEqual(s*.2*(b[3]-a[3]),sa,places=12)
            self.assertGreater(loss,0)
            # Independent closed form: 1/2 * tension * front speed * slack deficit.
            self.assertAlmostEqual(loss,.5*sa*s*(1-right),places=12)

    def test_invalid_front_states(self):
        for kw in (dict(left=.99),dict(right=1.01),dict(ea=0),dict(rho=True),dict(left=float('nan'))):
            with self.assertRaises(ValueError):o.states(**kw)


if __name__=='__main__':unittest.main()
