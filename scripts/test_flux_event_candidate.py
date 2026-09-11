import unittest
import numpy as np
from scripts.run_flux_arrest_reference import initial,run
from scripts import flux_event_candidate as solver


class EventCandidateTests(unittest.TestCase):
    def test_capacity_release_keeps_old_static_constraint_until_event(self):
        m,s=initial('capacity');end,row=solver.advance(m,s,1e-4,brake_capacity=109.55);reference=run(1e-7,'capacity')
        self.assertEqual(end.modes,(2,1));self.assertEqual([e['kind'] for e in end.events],['capacity']);self.assertGreater(end.physical[7],0.);self.assertLess(abs(row['energy_error']),1e-6)
        np.testing.assert_allclose(end.physical,reference['state']['physical'],atol=1e-6,rtol=0.)
        self.assertLess(abs(end.events[-1]['time']-reference['state']['events'][-1]['time']),1e-9)

    def test_invalid_duration_rejected(self):
        m,s=initial()
        for duration in (0.,-1.,float('nan'),np.float64(.001)):
            with self.assertRaises(ValueError):solver.advance(m,s,duration)

    def test_stiff_arrest_matches_resolved_explicit_reference(self):
        m,s=initial();end,row=solver.advance(m,s,2e-6,brake_capacity=150.,tolerance=1e-9);reference=run(5e-8)
        self.assertEqual(end.modes,(2,0));self.assertEqual(len(row['bridges']),1);self.assertLess(abs(row['energy_error']),1e-6)
        np.testing.assert_allclose(end.physical,reference['state']['physical'],atol=1e-6,rtol=0.)
        self.assertLess(abs(end.events[-1]['time']-reference['state']['events'][-1]['time']),1e-10)


if __name__=='__main__':unittest.main()
