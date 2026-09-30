from dataclasses import replace,asdict
import io,json,tempfile,unittest
from contextlib import redirect_stdout
from pathlib import Path
import numpy as np
from scripts import run_n10_service as a


class Tests(unittest.TestCase):
    def test_complete_grid_flag_is_native_serializable_and_rejects_bad_clock(self):
        grid=np.arange(301)*.01;samples=[dict(time_s=float(t)) for t in grid]
        flag=a.complete_grid(samples,grid);self.assertIs(flag,True)
        self.assertEqual(json.loads(json.dumps({'complete_samples':flag})),{'complete_samples':True})
        self.assertIs(a.complete_grid(samples[:-1],grid),False)
        for index in (0,100,300):
            broken=[r.copy() for r in samples];broken[index]['time_s']=float('nan')
            self.assertIs(a.complete_grid(broken,grid),False)
        self.assertIs(a.complete_grid([],[]),False)

    def test_actual_short_trace_and_complete_grid_report_are_saved(self):
        with tempfile.TemporaryDirectory() as root,redirect_stdout(io.StringIO()):
            output=Path(root)/'short';report=a.run(output,duration=.01)
            saved=json.loads((output/'summary.json').read_bytes())
            observations=[json.loads(line) for line in (output/'observations.jsonl').read_text().splitlines()]
        self.assertTrue(saved['checks']['complete_samples']);self.assertFalse(saved['passed'])
        self.assertFalse(saved['checks']['completed'])  # This is NOT a full mission.
        self.assertIsNone(saved['failure']);self.assertEqual(saved['duration_s'],.01)
        self.assertEqual(len([r for r in observations if r['channel']=='samples']),2)

    def test_target_has_smooth_stationary_endpoints_both_directions(self):
        for travel in (-.1,.1):
            for time,position in ((0.,1.),(.4,1.),(1.4,1.+travel),(3.,1.+travel)):
                q,v,acc=a.target(time,1.,travel)
                self.assertAlmostEqual(q,position,delta=1e-14);self.assertAlmostEqual(v,0.,delta=1e-14);self.assertAlmostEqual(acc,0.,delta=1e-13)
            for time in (.5,.8,1.2):
                eps=1e-5;q,v,acc=a.target(time,1.,travel)
                before=a.target(time-eps,1.,travel);after=a.target(time+eps,1.,travel)
                self.assertAlmostEqual((after[0]-before[0])/(2*eps),v,delta=1e-9)
                self.assertAlmostEqual((after[1]-before[1])/(2*eps),acc,delta=1e-8)

    def test_fixture_owns_every_added_model_and_supported_load(self):
        m,env,state,fixed,wear=a.fixture()
        for name in ('drive_loss','mesh_contact','thermal','pneumatic','valves','dump','inverter'):self.assertIsNotNone(getattr(m,name))
        self.assertEqual(m.mechanical.hook_mass,120.);self.assertEqual(m.mechanical.dry_mass,55.)
        self.assertEqual(m.electrical.gear.ratio,25.);self.assertEqual(m.electrical.current_limit,100.)
        self.assertTrue(set(range(6))<=set(fixed));self.assertNotIn(7,fixed)
        self.assertEqual(state.modes,(0,0));self.assertFalse(state.drive.isolated)
        actual=a.d.capacity_limits(m,state.drive.thermal_energy,(120.,None),state.drive.pneumatic_state)[1]
        self.assertAlmostEqual(actual,wear['nominal_torque_Nm'],delta=1e-10)
        y,rhs,_=a.d.interval(m,state.drive,fixed=fixed,clutch_capacity=120.,brake_capacity=None,environment=env)
        derivative=rhs(y);self.assertTrue(np.all(np.isfinite(derivative)))

    def test_exact_common_restart_and_command_endpoints(self):
        m,env,state,fixed,_=a.fixture();s=state.drive
        commands=[dict(time=0.,request=0.,clutch_capacity=120.,brake_capacity=None,isolated=False,pneumatic_control=asdict(s.pneumatic_control),dump_fault='none',inverter_powered=True)]
        blob=a.restart.pack(m,env,state,commands,dt=1e-6,energy_reference=a.h.accounted(m,state))
        mm,ee,ss,*_=a.restart.unpack(json.dumps(blob));self.assertEqual((m,env,state),(mm,ee,ss))
        self.assertEqual(a.demand(s,length=s.q[6],travel=-.1,mass=120.),0.)
        self.assertAlmostEqual(a.demand(replace(s,time=.2),length=s.q[6],travel=-.1,mass=120.),-120.*9.81)
        self.assertEqual(a.demand(replace(s,time=2.3),length=s.q[6],travel=-.1,mass=120.),0.)

    def test_observed_flow_uses_actual_valve_lag_not_command(self):
        m,env,state,fixed,_=a.fixture()
        state=replace(state,drive=replace(state.drive,pneumatic_control=a.pneu.Control(release=True)))
        observed=a.observe(m,state,lambda s:0.)
        self.assertEqual(observed['gas']['supply_flow_kg_s'],0.)
        instantaneous=a.pneu.evaluate(a.d.pneumatic_plant(m,state.drive.q),state.drive.pneumatic_state,state.drive.pneumatic_control)[1]
        self.assertGreater(instantaneous['supply_flow_kg_s'],0.)

    def test_declared_fault_fixtures_preserve_initial_load(self):
        normal=a.fixture()
        for name in a.SCENARIOS:
            m,env,state,fixed,_=a.fixture(name)
            self.assertEqual(m.mechanical,normal[0].mechanical)
            self.assertEqual(state.drive.q,normal[2].drive.q)
            self.assertEqual(state.drive.circuit,normal[2].drive.circuit)
            self.assertEqual(state.drive.pneumatic_state,normal[2].drive.pneumatic_state)
            if name=='no_release':self.assertEqual(m.pneumatic.plant.supply_area,0.)
            if name=='slow_release':self.assertEqual(m.valves.release_time_constant_s,.5)
        with self.assertRaises(ValueError):a.fixture('invented_fault')


if __name__=='__main__':unittest.main()
