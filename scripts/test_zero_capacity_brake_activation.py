import unittest
from dataclasses import replace
import numpy as np
from scripts import supported_carrier_person as fixture,person_event_continuation as hybrid
from scripts import zero_capacity_brake_activation as activation


class ActivationTests(unittest.TestCase):
    def test_both_directions_preserve_full_state_and_ledgers(self):
        m,y,duty,_=fixture.initial(2)
        radius=fixture.initial_drive.current.cable.carrier.geometry(m.drive.mechanical.carrier,y[6])[0]
        for sign in (-1,1):
            z=y.copy();z[15]=sign*.0001;z[17]=z[15]/radius
            s=hybrid.State(tuple(z),time=1.54,modes=(0,2),numerical_defect=.001,projection_work=0.)
            r=activation.activate(m,s,mechanical=m.drive.mechanical,base=fixture.join.evaluate,duty=duty,clutch_Nm=150.)
            self.assertEqual(r.physical,s.physical);self.assertEqual(r.time,s.time)
            self.assertEqual(r.numerical_defect,s.numerical_defect);self.assertEqual(r.projection_work,s.projection_work)
            self.assertEqual(r.modes,(0,sign));self.assertEqual(len(r.events),1)
            self.assertEqual(r.events[0]['projection_work'],0.);self.assertEqual(s.events,())

    def test_refuses_rest_wrong_mode_and_invalid_capacity(self):
        m,y,duty,_=fixture.initial(2);y[15]=0.;y[17]=0.
        s=hybrid.State(tuple(y),time=1.54,modes=(0,2))
        common=dict(mechanical=m.drive.mechanical,base=fixture.join.evaluate,duty=duty,clutch_Nm=150.)
        with self.assertRaises(ValueError):activation.activate(m,s,**common)
        with self.assertRaises(ValueError):activation.activate(m,replace(s,modes=(0,0)),**common)
        with self.assertRaises(ValueError):activation.activate(m,s,**{**common,'clutch_Nm':float('nan')})


if __name__=='__main__':unittest.main()
