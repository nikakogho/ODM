from dataclasses import replace
import unittest
from simulation.src.odm_sim import r14_transfer_1d as t


class OutputBrakeTests(unittest.TestCase):
    def fixture(self,load=100.,brake=100.,opened=True):
        p=t.Parameters(winding_width=.08,output_inertia=.0006,receiver_stiffness=50000.,
                       output_brake_capacity=brake,output_brake_start=0.,drive_off_time=0.,
                       clutch_open_time=0. if opened else 1e9,target_tension=load)
        x=p.receiver_position-load/p.receiver_stiffness; paid=x-load/p.cable_stiffness
        s=replace(t.initial(p),tick=1000,x=x,paid=paid,captured=True,capture_tick=0)
        return p,s

    def test_direct_brake_holds_1600n_with_clutch_open_and_drive_off(self):
        p,s=self.fixture(1600.)
        original=s; radius=t.geometry(p,s.paid)[0]
        for _ in range(1000): s=t.step(p,s)
        self.assertAlmostEqual(s.paid,original.paid,delta=1e-12)
        self.assertAlmostEqual(s.x,original.x,delta=1e-12)
        self.assertEqual(s.u,0.); self.assertEqual(s.brake_heat,0.)
        self.assertAlmostEqual(s.brake_housing_impulse,1600*radius*.1,delta=1e-9)

    def test_connected_static_hold_has_no_artificial_clutch_heat(self):
        p,s=self.fixture(opened=False)
        for _ in range(1000): s=t.step(p,s)
        self.assertEqual(s.u,0.); self.assertEqual(s.drive_u,0.)
        self.assertEqual(s.clutch_heat,0.); self.assertEqual(s.brake_heat,0.)

    def test_locked_stop_has_no_time_accumulating_creep(self):
        results=[]
        for dt in (.0001,.00002):
            p,s=self.fixture(brake=10.,opened=False);p=replace(p,dt=dt)
            s=replace(s,tick=round(.3/dt),u=.001,drive_u=.001)
            paid=s.paid
            radius,inertia,_=t.geometry(p,paid)
            # Nonzero initial speed has a real stopping distance. Bound the
            # time-discrete error against the constant-radius force solution.
            expected=(inertia+p.drive_output_referred_inertia)/radius**2*.001**2/(2*(10/radius-100))
            for _ in range(round(.1/dt)): s=t.step(p,s)
            self.assertEqual(s.u,0.);self.assertEqual(s.drive_u,0.)
            self.assertEqual(s.clutch_heat,0.)
            self.assertLess(abs((s.paid-paid)-expected),dt*.001)
            stopped=s.paid
            for _ in range(100):s=t.step(p,s)
            self.assertEqual(s.paid,stopped)
            results.append(s.paid)
        self.assertLess(abs(results[0]-results[1]),1e-8)

    def test_automatic_hold_uses_measured_quiet_interval_and_restarts(self):
        import json
        p,s=self.fixture(opened=False)
        p=replace(p,drive_off_time=1e9,output_brake_start=1e9,automatic_hold_brake=True,hold_settle_time=.02)
        s=replace(s,tick=3000)
        for _ in range(100):s=t.step(p,s)
        self.assertEqual(s.hold_candidate_tick,3000);self.assertEqual(s.hold_brake_tick,-1)
        restored=t.restore(p,json.loads(json.dumps(t.snapshot(p,s))))
        for _ in range(102):
            s=t.step(p,s);restored=t.step(p,restored)
        self.assertEqual(s,restored);self.assertEqual(s.hold_brake_tick,3200)

    def test_hold_timer_resets_on_motion_and_cannot_arm_without_capture(self):
        p,s=self.fixture(opened=False)
        p=replace(p,drive_off_time=1e9,output_brake_start=1e9,automatic_hold_brake=True)
        s=replace(s,tick=3000,hold_candidate_tick=2999,u=.1)
        self.assertEqual(t.step(p,s).hold_candidate_tick,-1)
        s=replace(s,captured=False,capture_tick=-1,hold_candidate_tick=-1,u=0.)
        self.assertEqual(t.step(p,s).hold_candidate_tick,-1)

    def test_hold_state_and_configuration_validation(self):
        p,s=self.fixture()
        for changes in (dict(hold_candidate_tick=2000),dict(hold_brake_tick=True),dict(hold_candidate_tick=1)):
            with self.assertRaises(ValueError):t.step(p,replace(s,**changes))
        with self.assertRaises(ValueError):replace(p,automatic_hold_brake=1)
        with self.assertRaises(ValueError):replace(p,hold_settle_time=0.)

    def test_insufficient_brake_does_not_claim_hold(self):
        p,s=self.fixture(1600.,brake=20.)
        paid=s.paid
        for _ in range(100): s=t.step(p,s)
        self.assertGreater(s.paid,paid); self.assertGreater(s.u,0.)

    def test_brake_does_not_stop_disconnected_drive_rotor(self):
        p,s=self.fixture();s=replace(s,drive_u=2.)
        b=t.step(p,s)
        self.assertEqual(b.u,0.);self.assertEqual(b.drive_u,2.)

    def test_moving_stop_heat_and_energy_balance(self):
        p,s=self.fixture(load=0.)
        s=replace(s,x=1.,paid=4.,u=2.,captured=False,capture_tick=-1)
        p=replace(p,launch_tail_force=0.,retrieval_tail_force=0.,launch_peak_force=0.)
        before=t.energy(p,s)
        for _ in range(1000): s=t.step(p,s)
        self.assertEqual(s.u,0.); self.assertGreater(s.brake_heat,0.)
        self.assertAlmostEqual(t.energy(p,s)+s.brake_heat+s.transported_energy,before,delta=1e-8)

    def test_brake_ramp_and_invalid_values(self):
        p,s=self.fixture(); s=replace(s,tick=0)
        self.assertGreater(t.step(p,s).u,0.)
        with self.assertRaises(ValueError): replace(p,output_brake_ramp=0.)
        with self.assertRaises(ValueError): replace(p,output_brake_capacity=-1.)
        with self.assertRaises(ValueError): t.step(p,replace(s,brake_heat=-1.))

if __name__=='__main__': unittest.main()
