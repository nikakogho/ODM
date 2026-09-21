import unittest
from dataclasses import replace
import numpy as np
from scripts import person_event_continuation as h,carrier_person_join as person
from scripts.test_carrier_person_join import model


class PersonContinuationTests(unittest.TestCase):
    def test_explicit_command_reselection_preserves_state_and_ledgers(self):
        m=model();y=person.initial(m,drive_state=person.current.initial(m.drive,speed=0.))
        s=h.State(tuple(y),modes=(0,0),numerical_defect=.001)
        released=h.command_boundary(m,s,mechanical=m.drive.mechanical,base=person.evaluate,duty=0.,caps=(0.,5.))
        self.assertEqual(released.modes,(2,0));self.assertEqual(released.physical,s.physical)
        self.assertEqual(released.time,s.time);self.assertEqual(released.numerical_defect,s.numerical_defect)
        self.assertEqual(released.projection_work,s.projection_work);self.assertEqual(released.events[-1]['kind'],'command')
        end,_=h.advance(m,released,.00001,mechanical=m.drive.mechanical,base=person.evaluate,heat_indices=np.r_[np.arange(m.drive_size-9,m.drive_size),m.size-1],friction_heat_indices=(m.drive_size-2,m.drive_size-1),duty_policy=lambda t,y:0.,capacity_policy=lambda t,y:(0.,5.))
        self.assertEqual(end.modes,(2,0));self.assertEqual(end.events,released.events)

    def test_command_boundary_does_not_lock_real_slip_or_accept_broken_history(self):
        m=model();y=person.initial(m);y[15]=.001;s=h.State(tuple(y),modes=(2,2))
        applied=h.command_boundary(m,s,mechanical=m.drive.mechanical,base=person.evaluate,duty=0.,caps=(0.,5.))
        self.assertEqual(applied.modes,(2,1));self.assertEqual(applied.physical,s.physical)
        bad=replace(applied,events=(*applied.events,{**applied.events[-1],'before':(0,0)}))
        with self.assertRaises(ValueError):h.validate_state(bad)
        bad=replace(applied,events=({**applied.events[0],'projection_work':1.},))
        with self.assertRaises(ValueError):h.validate_state(bad)

    def test_finite_ramp_preserves_absolute_clock_across_chunks(self):
        from scripts.brake_capacity_profile import Profile
        m=model();y=person.initial(m);y[15]=.001
        profile=Profile(clutch_Nm=0.,brake_Nm=5.,rise_s=.0001)
        s=h.State(tuple(y),modes=(2,1))
        kw=dict(mechanical=m.drive.mechanical,base=person.evaluate,heat_indices=np.r_[np.arange(m.drive_size-9,m.drive_size),m.size-1],friction_heat_indices=(m.drive_size-2,m.drive_size-1),duty_policy=lambda t,y:0.,capacity_policy=lambda t,y:profile.at(t),maximum_step=2e-6)
        whole,row=h.advance(m,s,.0002,**kw)
        first,_=h.advance(m,s,.000025,**kw)
        split,_=h.advance(m,first,.000175,**kw)
        self.assertEqual(whole.modes,(2,0));self.assertEqual(split.modes,whole.modes)
        self.assertEqual(len(whole.events),1);self.assertEqual(len(split.events),1)
        self.assertGreater(whole.events[0]['time'],0.)
        self.assertLess(abs(whole.events[0]['time']-split.events[0]['time']),1e-9)
        np.testing.assert_allclose(whole.physical,split.physical,atol=1e-8,rtol=1e-8)
        self.assertLess(abs(row['energy_error']),1e-7)
        self.assertGreater(whole.physical[m.drive_size-1],0.)

    def test_arrest_then_hold_without_resetting_person_or_heat(self):
        m=model();y=person.initial(m);y[15]=.001
        s=h.State(tuple(y));kw=dict(mechanical=m.drive.mechanical,base=person.evaluate,heat_indices=np.r_[np.arange(m.drive_size-9,m.drive_size),m.size-1],friction_heat_indices=(m.drive_size-2,m.drive_size-1),duty_policy=lambda t,y:0.,capacity_policy=lambda t,y:(0.,5.),maximum_step=1e-5)
        end,row=h.advance(m,s,.0002,**kw)
        self.assertTrue(end.events);self.assertEqual(end.events[0]['kind'],'zero_slip');self.assertEqual(end.modes,(2,0))
        self.assertEqual(end.time,.0002);self.assertEqual(end.physical[15],0.)
        self.assertGreater(end.physical[m.drive_size-1],0.);self.assertGreater(end.physical[-1],0.)
        self.assertLess(abs(row['energy_error']),1e-7)
        again,_=h.advance(m,end,.0001,**kw);self.assertGreaterEqual(again.physical[-1],end.physical[-1])
        self.assertEqual(again.physical[6],end.physical[6]);self.assertEqual(again.events,end.events)
        recorded,detail=h.advance(m,s,.0002,record_intervals=True,**kw)
        self.assertEqual(recorded,end);self.assertEqual(detail['energy_error'],row['energy_error'])
        self.assertEqual(len(detail['intervals']),2)
        self.assertEqual(detail['intervals'][0]['absolute_start_s'],0.)
        self.assertEqual(detail['intervals'][1]['absolute_start_s'],end.events[0]['time'])
        self.assertTrue(all(r['accepted_closure_m']<1e-9 for r in detail['intervals']))
        self.assertNotIn('intervals',row)

    def test_invalid_state_and_clock_rejected(self):
        m=model();s=h.State(tuple(person.initial(m)),time=-1.)
        with self.assertRaises(ValueError):h.advance(m,s,.001,mechanical=m.drive.mechanical,base=person.evaluate,heat_indices=(),friction_heat_indices=(),duty_policy=lambda t,y:0.,capacity_policy=lambda t,y:(0.,0.))

    def test_malformed_history_rejected_before_force_evaluation(self):
        from unittest.mock import Mock
        m=model();s=h.State(tuple(person.initial(m)))
        for broken in (replace(s,modes=(True,0)),replace(s,events=({},)),replace(s,events=({'time':float('nan')},))):
            base=Mock(side_effect=AssertionError('Invalid history reached physics'))
            with self.assertRaises(ValueError):h.advance(m,broken,.001,mechanical=m.drive.mechanical,base=base,heat_indices=(),friction_heat_indices=(),duty_policy=lambda t,y:0.,capacity_policy=lambda t,y:(0.,0.))
            base.assert_not_called()


if __name__=='__main__':unittest.main()
