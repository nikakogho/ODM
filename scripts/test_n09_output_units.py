import unittest
from types import SimpleNamespace
import numpy as np
from work import n09_swivel_output_units_probe as p


class Tests(unittest.TestCase):
    def test_units_and_refinement(self):
        m=SimpleNamespace(swivel_mass=1.,swivel_index=5,guide_index=6);active=[1,2,5,6]
        a=p.allocation(m,active,1e-7);b=p.allocation(m,active,1e-8)
        np.testing.assert_allclose(a,10*b,rtol=1e-15,atol=0.)
        np.testing.assert_allclose(a[:4],1e-8);np.testing.assert_allclose(a[4:6],1e-5)
        self.assertEqual(a[6],1e-6);self.assertAlmostEqual(a[7],1e-4)
        np.testing.assert_allclose(a[8:],1e-9)
    def test_invalid_model_and_tolerance(self):
        with self.assertRaises(ValueError):p.allocation(SimpleNamespace(swivel_mass=0.),[],1e-7)
        with self.assertRaises(ValueError):p.allocation(SimpleNamespace(swivel_mass=1.),[],1e-3)

    def test_internal_saved_state_is_json_normalized_for_strict_restore(self):
        from dataclasses import asdict
        from scripts import run_n10_sink_service as fixture
        m,e,state,fixed,_=fixture.fixture('healthy')
        with self.assertRaises(ValueError):p.a.restart.restore(p.legacy.native_template(state),asdict(state))
        restored=p.a.restart.restore(p.legacy.native_template(state),p.artifact_json.normalize(asdict(state)))
        self.assertEqual(restored,p.legacy.native_template(state))


if __name__=='__main__':unittest.main()
