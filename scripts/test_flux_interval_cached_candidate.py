import unittest
import json
from pathlib import Path
from dataclasses import replace,asdict
import numpy as np
from scripts import flux_interval_cached_candidate as c
from scripts.motor_hold_reference import initial
from scripts.artifact_json import normalize


class CachedIntervalTests(unittest.TestCase):
    def test_warm_interval_matches_reference(self):
        m,s,duty,_=initial();settings=dict(duty=duty,clutch_capacity=1000.,brake_capacity=0.);a,r,cache=c.advance(m,s,.0002,**settings);b,_,_=c.advance(m,a,.0002,cache=cache,**settings);ref,_=c.reference.advance(m,a,.0002,**settings)
        np.testing.assert_allclose(b.physical,ref.physical,atol=1e-7,rtol=0.)
        self.assertLess(abs(c.h.accounted(m,b)-c.h.accounted(m,s)),1e-6)

    def test_incompatible_hint_and_invalid_age_rejected(self):
        m,s,duty,_=initial();settings=dict(duty=duty,clutch_capacity=1000.,brake_capacity=0.);a,_,cache=c.advance(m,s,.0002,**settings)
        with self.assertRaises(ValueError):c.advance(m,a,.0002,cache=replace(cache,key='wrong'),**settings)
        with self.assertRaises(ValueError):c.advance(m,a,.0002,maximum_cache_age=0.,**settings)
        with self.assertRaises(ValueError):c.advance(m,a,.0002,cache=replace(cache,created_at=1.),**settings)
        with self.assertRaises(ValueError):c.advance(m,a,.0002,cache=cache,**{**settings,'clutch_capacity':800.})
        _,report,_=c.advance(m,a,.0002,cache=cache,maximum_cache_age=.0001,**settings)
        self.assertFalse(report['cache_used'])

    def test_moving_witness_refreshes_and_matches_reference(self):
        witness=json.loads(Path('work/r12-cached-jacobian-witness-v1/failure.json').read_text());m,_,_,_=initial();m=replace(m,gear=replace(m.gear,mesh_stiffness=1e5));raw=witness['state'];s=c.h.State(**{**raw,'physical':tuple(raw['physical']),'modes':tuple(raw['modes']),'events':tuple(raw['events'])});kwargs=witness['settings'];a,r,_=c.advance(m,s,witness['duration'],**kwargs);b,_=c.reference.advance(m,s,witness['duration'],**kwargs)
        self.assertEqual(normalize(asdict(m)),witness['model'])
        self.assertGreater(r['jacobian_refreshes'],0)
        np.testing.assert_allclose(a.physical,b.physical,atol=1e-7,rtol=0.)


if __name__=='__main__':unittest.main()
