import copy,unittest,tempfile,json
from pathlib import Path
from dataclasses import replace
import numpy as np
from scripts import n06_launch as f,n05_stiff_interval as stiff
a=f.a


class Tests(unittest.TestCase):
    def fixture(self):
        c=f.reference();m,base,s,fixed,info=f.initial(c)
        memory=dict(phase='flight',anchor=None)
        return c,m,base,s,fixed,info,f.Environment(base,c,memory)

    def test_inventory_mass_and_state_are_same_runtime(self):
        c,m,base,s,fixed,info,e=self.fixture()
        self.assertIsInstance(s,a.h.State);a.d.validate(m,s.drive)
        self.assertAlmostEqual(info['total_mass_kg'],165.85401240400544)
        self.assertAlmostEqual(s.drive.q[6],.21)
        self.assertGreater(m.mechanical.drum_axial_inertia,.007)
        self.assertEqual(m.mechanical.total_length,20.)
        self.assertNotIn(6,fixed)

    def test_launch_work_force_and_action_reaction(self):
        c,m,base,s,fixed,info,e=self.fixture();q=np.asarray(s.drive.q);v=np.zeros(m.mechanical.size)
        launch=base.springs[-1];force,heat,energy=launch.evaluate(m.mechanical,q,v)
        self.assertAlmostEqual(energy,500.);self.assertEqual(heat,0.)
        self.assertAlmostEqual(force[8],2500.)
        np.testing.assert_allclose(force[:3]+force[7:10],0.,atol=1e-10)
        for index in (0,1,2,3,4,5,7,8,9):
            plus=q.copy();minus=q.copy();plus[index]+=1e-6;minus[index]-=1e-6
            derivative=(launch.evaluate(m.mechanical,plus,v)[2]-launch.evaluate(m.mechanical,minus,v)[2])/2e-6
            self.assertAlmostEqual(force[index],-derivative,places=4)

    def test_passive_drag_stop_and_receiver_power(self):
        c,m,base,s,fixed,info,e=self.fixture();q=np.array(s.drive.q);v=np.zeros(m.mechanical.size)
        rng=np.random.default_rng(412)
        for phase in ('flight','entering','retained'):
            e.memory['phase']=phase;e.memory['anchor']=c['receiver']['center_m']
            q[7:10]=np.asarray(c['receiver']['center_m'])+[0.,.1,0.]
            q[6]=m.mechanical.total_length-.1
            for _ in range(10):
                v[:]=rng.normal(size=len(v));force,heat,u=e.extra(q,v)
                self.assertGreaterEqual(heat,-1e-10)
                eps=1e-7
                udot=(e.extra(q+eps*v,np.zeros_like(v))[2]-e.extra(q-eps*v,np.zeros_like(v))[2])/(2*eps)
                self.assertLess(abs(force@v+heat+udot),.002)

    def test_capture_adds_no_initial_energy_or_velocity_reset(self):
        c,m,base,s,fixed,info,e=self.fixture();q=np.array(s.drive.q);q[7:10]=np.asarray(c['receiver']['center_m'])+[0.,.04,0.]
        e.memory['phase']='entering';before=e.potential(q)
        e.memory.update(phase='retained',anchor=q[7:10].tolist())
        self.assertEqual(e.potential(q),before)

    def test_failed_capture_preserves_state_and_accounts_released_energy(self):
        c,m,base,s,fixed,info,e=self.fixture();q=np.array(s.drive.q);q[7:10]=np.asarray(c['receiver']['center_m'])+[0.,.04,0.]
        s=replace(s,drive=replace(s.drive,q=tuple(map(float,q))))
        e.memory.update(phase='retained',anchor=c['receiver']['center_m'],released_energy_J=0.,events=[])
        before=a.energy(m,e,s);saved=s.drive
        f.fail_capture(e,s.drive,e.memory,'retention_failure')
        self.assertEqual(s.drive,saved);self.assertEqual(e.memory['phase'],'failed_capture')
        self.assertAlmostEqual(a.energy(m,e,s)+e.memory['released_energy_J'],before)

    def test_zero_drag_zero_gravity_free_recoil_momentum(self):
        c=f.reference();c['input']['gravity_m_s2']=[0.,0.,0.];c['air']['density_kg_m3']=0.;c['payout']['drag_N']=0.
        m,base,s,fixed,info=f.initial(c);env=f.Environment(base,c,dict(phase='flight',anchor=None));mm=m.mechanical
        G=np.zeros((mm.size,3));G[:3]=np.eye(3)
        for i in range(mm.cells):G[7+3*i:10+3*i]=np.eye(3)
        G[mm.size-8:mm.size-5]=np.eye(3)
        def momentum(state):return G.T@a.w.mass(mm,np.asarray(state.drive.q))@np.asarray(state.drive.v)
        initial=momentum(s);energy=a.energy(m,env,s)
        for _ in range(25):s=a.h.step(m,s,2e-6,environment=env,isolated=True)
        np.testing.assert_allclose(momentum(s),initial,atol=1e-8,rtol=0)
        self.assertLess(s.drive.v[1],0.);self.assertGreater(s.drive.v[8],0.)
        self.assertLess(abs(a.energy(m,env,s)-energy),1e-6)

    def test_zero_drag_slack_massless_line_ballistic_limit(self):
        c=f.reference();c['air']['density_kg_m3']=0.;c['payout']['drag_N']=0.
        c['input']['cable']['density_kg_m']=1e-9
        next(r for r in c['input']['package']['components'] if r['name']=='left_rope')['mass_kg']=2e-8
        m,base,s,fixed,info=f.initial(c);q=np.array(s.drive.q);v=np.array(s.drive.v)
        q[8]=c['input']['outlet_assembly_m'][1]+.1;v[8]=2.
        s=replace(s,drive=replace(s.drive,q=tuple(map(float,q)),v=tuple(map(float,v))))
        env=f.Environment(base,c,dict(phase='flight',anchor=None,launch_exited=True))
        end,row=stiff.advance(m,env,s,.002,fixed=fixed,clutch_capacity=0.,brake_capacity=0.,isolated=True,tolerance=1e-9)
        self.assertAlmostEqual(end.drive.q[8],q[8]+.002*v[8]-.5*9.81*.002**2,places=9)
        self.assertAlmostEqual(end.drive.v[8],v[8]-9.81*.002,places=7)

    def test_lifecycle_root_uses_actual_time_and_shared_state(self):
        c,m,base,s,fixed,info,e=self.fixture()
        fixed=(*fixed,7,8,9)
        end,row=stiff.advance(m,e,s,.001,fixed=fixed,clutch_capacity=0.,brake_capacity=0.,isolated=True,
            state_events=(('clock',lambda state:state.time-.0002,1),))
        self.assertEqual(row['event'],'clock');self.assertAlmostEqual(end.drive.time,.0002,places=12)
        self.assertLess(abs(row['energy_error_J']),1e-6)

    def test_event_at_start_has_zero_heat_and_no_clock_jump(self):
        c,m,base,s,fixed,info,e=self.fixture()
        end,row=stiff.advance(m,e,s,.001,fixed=(*fixed,7,8,9),clutch_capacity=0.,brake_capacity=0.,isolated=True,
            state_events=(('immediate',lambda state:state.time,1),))
        self.assertEqual(row['event'],'immediate');self.assertEqual(end.drive.time,s.drive.time)
        self.assertEqual(end.drive.environment_heat,s.drive.environment_heat)

    def test_brake_clock_does_not_depend_on_solver_substeps(self):
        c=f.reference();memory=dict(retained_time=.7)
        cap,next_time=f.brake_command(c,memory,.731,'hit')
        self.assertEqual(cap,f.brake_command(c,memory,.7349,'hit')[0])
        self.assertAlmostEqual(next_time,.735)
        self.assertGreater(f.brake_command(c,memory,.736,'hit')[0],cap)

    def test_restart_roundtrip_and_tamper_rejection(self):
        c,m,base,s,fixed,info,e=self.fixture()
        memory=dict(phase='loaded',triggered=False,launch_exited=False,entry_time=None,retained_time=None,anchor=None,events=[],released_energy_J=0.,peaks={},maximum_energy_error_J=0.)
        data=f.pack(c,m,base,s,memory,'hit',dict(tolerance=1e-7,maximum_step=.002,outer_step=.02),a.energy(m,e,s))
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/'restart.json';path.write_text(a.restart.canonical(data))
            restored=f.unpack(path)
            self.assertEqual(restored[3],s)
            data['payload']['memory']['triggered']=True;path.write_text(a.restart.canonical(data))
            with self.assertRaisesRegex(ValueError,'integrity'):f.unpack(path)

    def test_invalid_configuration_not_silently_repaired(self):
        for group,key,value in [('launch','work_J',-1.),('payout','drag_N',-1.),('receiver','normal',[1.,1.,0.])]:
            c=f.reference();c[group][key]=value
            with self.assertRaises(ValueError):f.initial(c)
        c=f.reference();c['launch']['unknown']=1
        with self.assertRaises(ValueError):f.initial(c)


if __name__=='__main__':unittest.main()
