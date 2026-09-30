import copy,unittest,tempfile,json
from dataclasses import replace
from pathlib import Path
import numpy as np
from scripts import n07_mission as f
a=f.a


class Tests(unittest.TestCase):
    def fixture(self):
        # A deliberately synthetic unit fixture, not a source-relabelled old
        # trajectory. Actual launch/mission continuation is checked separately.
        c=f.launch.reference();m,base,s,_,_=f.launch.initial(c)
        q=list(s.drive.q);q[6]=10.5
        anchor=np.array(c['receiver']['center_m'])+.02*np.array(c['receiver']['normal'])
        q[7:10]=anchor.tolist()
        s=replace(s,drive=replace(s.drive,q=tuple(q),time=2.))
        memory=dict(phase='retained',triggered=True,launch_exited=True,
            entry_time=1.,retained_time=1.008,anchor=anchor.tolist(),events=[],
            released_energy_J=0.,peaks={},maximum_energy_error_J=0.)
        config=f.reference();env,fixed,control=f.join(c,m,base,s,memory,config)
        return c,m,base,s,memory,env,fixed,control

    def test_join_retains_every_physical_state_and_energy(self):
        c,m,base,s,memory,env,fixed,control=self.fixture()
        self.assertEqual(s.drive.time,2.)
        self.assertEqual(s.drive.q[6],10.5)
        self.assertEqual(env.potential(s.drive.q),env.launch_environment.potential(s.drive.q))
        self.assertNotIn(1,fixed);self.assertNotIn(m.mechanical.size-7,fixed)
        self.assertEqual(s.drive.v[1],0.)
        self.assertEqual(env.contacts(s.drive.q,s.drive.v)[2],0.)

    def test_capture_failure_and_unsynchronized_drive_inhibit_join(self):
        c,m,base,s,memory,env,fixed,control=self.fixture();memory['phase']='miss'
        with self.assertRaisesRegex(ValueError,'retained'):f.join(c,m,base,s,memory,f.reference())
        memory['phase']='retained';v=list(s.drive.v);v[-1]=1.
        with self.assertRaisesRegex(ValueError,'synchronization'):f.join(c,m,base,replace(s,drive=replace(s.drive,v=tuple(v))),memory,f.reference())

    def test_unreachable_take_up_threshold_rejected(self):
        c,m,base,s,memory,env,fixed,control=self.fixture();config=f.reference();config['taut_detection_force_N']=30.
        with self.assertRaisesRegex(ValueError,'Unreachable'):f.join(c,m,base,s,memory,config)

    def test_decision_clock_does_not_follow_solver_retry_endpoints(self):
        control=dict(decision_origin_s=2.,decision_index=0)
        self.assertEqual(f.decision_tick(control,2.,.02),(True,2.02))
        for now in (2.00001,2.003,2.013):self.assertEqual(f.decision_tick(control,now,.02),(False,2.02))
        self.assertEqual(f.decision_tick(control,2.02,.02),(True,2.04))
        with self.assertRaisesRegex(RuntimeError,'Missed'):f.decision_tick(control,2.10,.02)

    def test_handover_guard_observes_bodies_material_and_hook(self):
        c,m,base,s,memory,env,fixed,control=self.fixture()
        for index in (1,6,8,m.mechanical.size-7):
            v=list(s.drive.v);v[index]=.04
            result=f.motion_diagnostics(m,env,replace(s.drive,v=tuple(v)))
            self.assertGreaterEqual(result['handover_speed_m_s'],.04)

    def test_cradle_has_no_tension_and_nonnegative_physical_heat(self):
        c,m,base,s,memory,env,fixed,control=self.fixture();q=np.array(s.drive.q);v=np.array(s.drive.v);i=m.mechanical.size-7
        for speed in (-1.,-.01,0.,.01,1.):
            q[i]=env.floor['person']-.002;v[i]=speed
            force,heat,u,loads=env.contacts(q,v)
            self.assertGreaterEqual(loads['person'],0.);self.assertGreaterEqual(heat,0.)
            udot=-env.config['floor_stiffness_N_m']*.002*speed
            self.assertAlmostEqual(force@v+heat+udot,0.,places=8)
        q[i]=env.floor['person']+.001
        force,heat,u,loads=env.contacts(q,v);self.assertEqual(loads['person'],0.)

    def test_material_damping_is_negative_power(self):
        c,m,base,s,memory,env,fixed,control=self.fixture();control.update(phase='stop',target_length_m=s.drive.q[6])
        command=f.command(m,env,control)
        for rate in (-.1,.1):
            v=list(s.drive.v);v[6]=rate;force=command(replace(s.drive,v=tuple(v)))
            self.assertAlmostEqual((force-control['feed_N'])*rate,-env.config['velocity_gain_N_s_m']*rate**2)

    def test_slack_controller_uses_actual_excess_not_new_initialization(self):
        c,m,base,s,memory,env,fixed,control=self.fixture();command=f.command(m,env,control)
        self.assertLess(command(s.drive),0.)
        q=list(s.drive.q);q[6]=8.49
        near=replace(s.drive,q=tuple(q));self.assertGreater(command(near),command(s.drive))

    def test_complete_join_restart_preserves_contact_and_controller_memory(self):
        c,m,base,s,memory,env,fixed,control=self.fixture();control['prehistory']=dict(join_time=2.)
        numerics=dict(tolerance=1e-7,maximum_step=.002,outer_step=.02)
        data=f.pack(c,m,base,s,memory,control,env.config,a.energy(m,env,s),numerics)
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/'restart.json';path.write_text(a.restart.canonical(data))
            restored=f.unpack(path)
            self.assertEqual(restored[3],s);self.assertEqual(restored[6],control);self.assertEqual(restored[7].floor,env.floor)
            data['payload']['controller']['phase']='hold';data['sha256']=a.restart.digest(data['payload']);path.write_text(a.restart.canonical(data))
            with self.assertRaisesRegex(ValueError,'isolation'):f.unpack(path)

    def test_contact_join_matches_small_step_physical_reference(self):
        c,m,base,s,memory,env,fixed,control=self.fixture()
        s=a.h.step(m,s,1e-5,environment=env,fixed=fixed,request=-50.,clutch_capacity=120.,brake_capacity=0.,isolated=False)
        explicit=s
        for _ in range(20):explicit=a.h.step(m,explicit,1e-5,environment=env,fixed=fixed,request=-50.,clutch_capacity=120.,brake_capacity=0.,isolated=False)
        implicit,row=f.stiff.advance(m,env,s,.0002,fixed=fixed,request=-50.,clutch_capacity=120.,brake_capacity=0.,isolated=False,tolerance=1e-9,maximum_step=1e-5)
        self.assertIsNone(row['event'])
        for key in ('q','v','circuit'):np.testing.assert_allclose(getattr(implicit.drive,key),getattr(explicit.drive,key),atol=2e-6,rtol=0.)
        self.assertLess(abs(row['energy_error_J']),1e-6)


if __name__=='__main__':unittest.main()
