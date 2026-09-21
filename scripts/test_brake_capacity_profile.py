import unittest
from types import SimpleNamespace
from scripts.brake_capacity_profile import Profile
from simulation.src.odm_sim.stage04_dynamics import _brake_fraction


class BrakeProfileTests(unittest.TestCase):
    def test_matches_existing_delay_ramp_and_plateau(self):
        p=Profile(delay_s=.02,rise_s=.05)
        old=SimpleNamespace(brake_fault_delay_s=p.delay_s,brake_application_duration_s=p.rise_s)
        for t in (0.,.019,.02,.021,.045,.07,.1):
            self.assertEqual(p.at(t)[1],150*_brake_fraction(old,t,0.))
        self.assertEqual(p.at(.045)[0],150.)

    def test_invalid_capacity_time_and_delay(self):
        for kwargs in ({'rise_s':0},{'delay_s':-1},{'brake_Nm':float('nan')},{'clutch_Nm':True}):
            with self.assertRaises(ValueError):Profile(**kwargs)
        for t in (-1,float('inf'),True):
            with self.assertRaises(ValueError):Profile().at(t)


if __name__=='__main__':unittest.main()
