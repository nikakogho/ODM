import unittest
from types import SimpleNamespace
from scripts.brake_capacity_profile import Profile,schedule_steps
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

    def test_connection_time_includes_delay(self):
        p=Profile.from_connection_times(response_s=.04,connection_s=.08)
        self.assertEqual((p.delay_s,p.rise_s),(.04,.04))
        for t,value in ((0.,0.),(.02,0.),(.04,0.),(.06,75.),(.08,150.),(.1,150.)):
            self.assertAlmostEqual(p.at(t)[1],value)
        self.assertEqual(schedule_steps(p,.08),(16,8))
        self.assertEqual(schedule_steps(Profile(),.05),(10,0))

    def test_invalid_timing_and_incomplete_schedules(self):
        for response,connection in ((-.01,.08),(.04,.04),(.05,.04),(True,.08),(0.,float('nan')),(float('inf'),.08)):
            with self.assertRaises(ValueError):Profile.from_connection_times(response_s=response,connection_s=connection)
        p=Profile(delay_s=.04,rise_s=.04)
        for duration,step in ((.05,.005),(.081,.005),(.08,.003),(.08,0.),(float('nan'),.005),(True,.005),(1.1,.005)):
            with self.assertRaises(ValueError):schedule_steps(p,duration,step)
        with self.assertRaises(ValueError):schedule_steps(Profile(delay_s=.041,rise_s=.039),.08)


if __name__=='__main__':unittest.main()
