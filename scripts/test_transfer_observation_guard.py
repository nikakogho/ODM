import unittest
from dataclasses import asdict
from scripts import transfer_observation_guard as g


class GuardTests(unittest.TestCase):
    def sample(self,t,**values):
        row=dict(sampled_at=t,current=0.,speed=0.,torque=0.,current_error=0.,speed_error=0.,torque_error=0.);row.update(values);return g.Observation(**row)

    def history(self,brake=True):
        s=g.State()
        for i in range(20):s,r=g.update(g.Parameters(),s,time=i*.001,observation=self.sample(i*.001),brake_confirmed=brake)
        return s,r

    def test_fresh_quiet_complete_dwell(self):self.assertTrue(self.history()[1]['allow_disconnect'])
    def test_first_quiet_observation_does_not_credit_previous_interval(self):
        s=g.State();p=g.Parameters(dwell=.01,maximum_gap=.01)
        s,r=g.update(p,s,time=.01,observation=self.sample(.01),brake_confirmed=True)
        self.assertFalse(r['allow_disconnect'])
        s,r=g.update(p,s,time=.019,observation=self.sample(.019),brake_confirmed=True)
        self.assertFalse(r['allow_disconnect'])
        s,r=g.update(p,s,time=.02,observation=self.sample(.02),brake_confirmed=True)
        self.assertTrue(r['allow_disconnect'])
    def test_unconfirmed_brake_never_qualifies(self):self.assertFalse(self.history(False)[1]['allow_disconnect'])

    def test_missing_and_repeated_and_stale_reset(self):
        s,_=self.history()
        for observation in (None,self.sample(s.last_sample),self.sample(.02)):
            state,r=g.update(g.Parameters(),s,time=.03,observation=observation,brake_confirmed=True)
            self.assertFalse(r['allow_disconnect']);self.assertIsNone(state.quiet_since)

    def test_uncertainty_and_boundary_fail_closed(self):
        s,_=self.history()
        for name in ('current','speed','torque'):
            for values in ({name:1.},{name:.9,name+'_error':.11}):
                state,r=g.update(g.Parameters(),s,time=.02,observation=self.sample(.02,**values),brake_confirmed=True)
                self.assertFalse(r['allow_disconnect']);self.assertIsNone(state.quiet_since)

    def test_large_sample_gap_restarts_dwell(self):
        s,_=self.history();state,r=g.update(g.Parameters(),s,time=.025,observation=self.sample(.025),brake_confirmed=True)
        self.assertFalse(r['allow_disconnect']);self.assertEqual(state.quiet_since,.025)

    def test_restore_matches_uninterrupted(self):
        s,_=self.history();restored=g.State(**asdict(s));kwargs=dict(time=.02,observation=self.sample(.02),brake_confirmed=True)
        self.assertEqual(g.update(g.Parameters(),s,**kwargs),g.update(g.Parameters(),restored,**kwargs))

    def test_corrupt_history_and_future_sample_rejected(self):
        with self.assertRaises(ValueError):g.State(time=1.,last_sample=.5,quiet_since=.6)
        with self.assertRaises(ValueError):g.update(g.Parameters(),g.State(),time=0.,observation=self.sample(1.),brake_confirmed=True)
        with self.assertRaises(ValueError):self.sample(0.,current_error=-1.)

    def test_physical_runner_rejects_invalid_uncertainty_before_integration(self):
        from scripts.load_transfer_reference import run_controlled
        for errors in ((-.1,0.,0.),(float('nan'),0.,0.),[0.,0.,0.],(True,0.,0.)):
            with self.assertRaises(ValueError):run_controlled(observation_errors=errors)


if __name__=='__main__':unittest.main()
