import unittest
from pathlib import Path
from dataclasses import asdict
from scripts.resume_rotating_lifecycle import load
from experiments import variational_capture as c


class ResumeTests(unittest.TestCase):
    def test_saved_complete_state_resumes_deterministically(self):
        path=Path('work/r25-rotating-lifecycle-v2/summary.json')
        prior,m,base,r,s,p,control=load(path)
        before=c.accounted(m,base,r,s)
        self.assertAlmostEqual(before-prior['energy_reference'],prior['max_energy_error'],delta=.0001)
        loaded=load(path)
        a=c.step(m,base,r,s,1e-5,clutch_capacity=10.,request=-100.)
        b=c.step(loaded[1],loaded[2],loaded[3],loaded[4],1e-5,clutch_capacity=10.,request=-100.)
        self.assertEqual(a,b)
        self.assertIsNotNone(s.anchor);self.assertTrue(s.crossed);self.assertFalse(s.failed)
        self.assertEqual(control.arrest_release_time,prior['controller']['arrest_release_time'])


if __name__=='__main__':unittest.main()
