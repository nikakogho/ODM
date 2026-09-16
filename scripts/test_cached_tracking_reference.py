import unittest
import numpy as np
from scripts import cached_tracking_reference as cached


class CachedReferenceTests(unittest.TestCase):
    def test_exact_reference_parity_including_ramp_boundaries(self):
        rng=np.random.default_rng(91312)
        for i in range(12):
            p=cached.original.Parameters(float(rng.uniform(80,200)),float(rng.uniform(.1,100)),float(rng.uniform(1e4,3e6)),float(rng.uniform(100,1000)))
            for t in (0.,1e-8,.1,p.ramp-1e-12,p.ramp,p.ramp+1e-12,.5,.7):
                a=cached.original.reference(p,t);b=cached.reference(p,t)
                for x,y in zip(a,b):np.testing.assert_array_equal(x,y)

    def test_invalid_clock_and_bounded_cache(self):
        p=cached.original.Parameters(120.,40.,40000.,200.)
        for t in (-1.,float('nan'),True):
            with self.assertRaises(ValueError):cached.reference(p,t)
        self.assertEqual(cached.coefficients.cache_info().maxsize,128)


if __name__=='__main__':unittest.main()
