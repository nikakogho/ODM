import unittest
from dataclasses import replace
import numpy as np
from scripts import flux_interval_cached_candidate as c
from scripts.motor_hold_reference import initial


class CachedIntervalTests(unittest.TestCase):
    def test_warm_interval_matches_reference(self):
        m,s,duty,_=initial();settings=dict(duty=duty,clutch_capacity=1000.,brake_capacity=0.);a,r,cache=c.advance(m,s,.0002,**settings);b,_,_=c.advance(m,a,.0002,cache=cache,**settings);ref,_=c.reference.advance(m,a,.0002,**settings)
        np.testing.assert_allclose(b.physical,ref.physical,atol=1e-7,rtol=0.)
        self.assertLess(abs(c.h.accounted(m,b)-c.h.accounted(m,s)),1e-6)

    def test_incompatible_hint_and_invalid_age_rejected(self):
        m,s,duty,_=initial();settings=dict(duty=duty,clutch_capacity=1000.,brake_capacity=0.);a,_,cache=c.advance(m,s,.0002,**settings)
        with self.assertRaises(ValueError):c.advance(m,a,.0002,cache=replace(cache,key='wrong'),**settings)
        with self.assertRaises(ValueError):c.advance(m,a,.0002,maximum_cache_age=0.,**settings)


if __name__=='__main__':unittest.main()
