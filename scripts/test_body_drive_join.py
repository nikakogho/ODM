import unittest
from dataclasses import replace
import numpy as np
from scripts import body_drive_join as a,test_body_winding_join as fixture,body_winding_join as body
from simulation.src.odm_sim.r30_winding_inputs import reference


class DriveBodyTests(unittest.TestCase):
    def test_every_static_or_free_mode_advances_and_accounts_energy(self):
        m=self.model()
        for mode in ('free','clutch','brake','both'):
            s=a.initial(m,mode=mode,stretch=1.001);energy=a.accounted(m,s);end=a.step(m,s,1e-5)
            self.assertEqual(end.mode,mode);self.assertLess(abs(a.accounted(m,end)-energy),1e-7)

    def model(self):return a.Model(fixture.JoinedTests().model(),a.d.electrical.from_inputs(reference()))

    def test_actual_current_and_reciprocal_body_transfer_conserve_energy(self):
        m=self.model();s=a.initial(m,mode='clutch',stretch=1.001);s=replace(s,circuit=(1.,*s.circuit[1:]));before=a.accounted(m,s);p0=body.evaluate(m.mechanical,s.q,s.v);start=s
        for _ in range(20):s=a.step(m,s,1e-5,request=-100.)
        self.assertNotEqual(s.circuit[0],start.circuit[0]);self.assertGreater(np.linalg.norm(s.v[m.mechanical.mechanical.size:]),1e-5)
        self.assertLess(abs(a.accounted(m,s)-before),1e-7);after=body.evaluate(m.mechanical,s.q,s.v)
        for name in ('momentum','angular_momentum'):np.testing.assert_allclose(after[name],p0[name],atol=1e-9)

    def test_static_brake_and_clutch_hold_exactly(self):
        m=self.model();s=a.initial(m,mode='both',stretch=1.001);end=a.step(m,s,1e-5,request=-1.)
        self.assertEqual(s.q[6],end.q[6]);self.assertEqual(end.v[6],0.)
        self.assertEqual(end.v[m.mechanical.mechanical.size-1],0.)

    def test_overloaded_static_port_is_not_reported_as_held(self):
        m=self.model();s=a.initial(m,mode='both',stretch=1.01)
        with self.assertRaises(a.d.CapacityTransition):a.step(m,s,1e-5,brake_capacity=1e-8)

    def test_step_halving_and_explicit_isolation(self):
        m=self.model();s=a.initial(m,mode='clutch');s=replace(s,circuit=(1.,*s.circuit[1:]));out=[]
        for count,dt in ((10,1e-5),(20,5e-6)):
            state=s
            for _ in range(count):state=a.step(m,state,dt,request=-10.,isolated=True)
            self.assertTrue(state.isolated);self.assertGreater(state.circuit[7],0.);self.assertEqual(state.circuit[5],0.);out.append(state)
        for name in ('q','v','circuit'):np.testing.assert_allclose(getattr(out[0],name),getattr(out[1],name),atol=1e-7,rtol=0.)

    def test_corrupt_heat_or_duplicate_rotor_rejected(self):
        m=self.model();s=a.initial(m)
        with self.assertRaises(ValueError):a.step(m,replace(s,environment_heat=-1.),1e-5)
        with self.assertRaises(ValueError):replace(m,mechanical=replace(m.mechanical,mechanical=replace(m.mechanical.mechanical,motor_axial_inertia=.1)))

    def test_motor_command_changes_person_motion_not_just_electrical_ledger(self):
        m=self.model();start=a.initial(m,mode='clutch',stretch=1.001);states=[]
        for request in (0.,-100.):
            state=start
            for _ in range(100):state=a.step(m,state,1e-5,request=request)
            states.append(state)
        n=m.mechanical.mechanical.size
        self.assertGreater(np.linalg.norm(np.array(states[0].v[n:])-states[1].v[n:]),1e-12)


if __name__=='__main__':unittest.main()
