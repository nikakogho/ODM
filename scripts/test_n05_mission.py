import unittest
from types import SimpleNamespace
import numpy as np
from scripts import n05_mission as mission,artifact_json


class Tests(unittest.TestCase):
    def test_controller_has_plain_finite_scalar_boundary(self):
        control=dict(feed_force_N=-1600.,released=True,travel_m=.5,initial_carrier_y_m=np.float64(.1),moving_mass_kg=165.,
            initial_length_m=8.,position_gain_N_m=1000.,velocity_gain_N_s_m=900.)
        command=mission.controller(None,control,'nominal')
        for t in (0.,.2,1.1,4.,5.2,7.):
            s=SimpleNamespace(time=np.float64(t),q=np.zeros(18),v=np.zeros(18));value=command(s)
            self.assertIs(type(value),float);self.assertTrue(np.isfinite(value))

    def test_numpy_boolean_report_can_be_written(self):
        text=artifact_json.dumps(dict(checks=dict(position=np.bool_(False))))
        self.assertIn('false',text)

    def test_spool_velocity_feedback_is_dissipative(self):
        control=dict(feed_force_N=-1600.,released=True,travel_m=.5,moving_mass_kg=165.,initial_length_m=8.,position_gain_N_m=1000.,velocity_gain_N_s_m=900.)
        command=mission.controller(None,control,'nominal');q=np.zeros(18);q[6]=7.5
        for velocity in (-2.,-.1,.1,2.):
            v=np.zeros(18);v[6]=velocity;s=SimpleNamespace(time=4.5,q=q,v=v)
            self.assertAlmostEqual((command(s)-control['feed_force_N'])*velocity,-900*velocity**2)


if __name__=='__main__':unittest.main()
