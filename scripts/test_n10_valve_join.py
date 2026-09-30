from dataclasses import replace,asdict
import json,unittest
import numpy as np
from scripts import n10_valves as valve,n10_pneumatic as pneu,test_n10_pneumatic_join as fixture,n05_stiff_interval as stiff,variational_restart as restart,n04_model as adapter
from experiments import variational_electrical as d,variational_hybrid as h,variational_environment as e


class Tests(unittest.TestCase):
    def fixture(self):
        m,_,fixed=fixture.Tests().fixture();m=replace(m,valves=valve.Parameters())
        return m,replace(d.initial(m),isolated=True,pneumatic_control=pneu.Control(release=True)),fixed

    def test_owned_pilot_bus_power_and_state_map(self):
        m,s,fixed=self.fixture();old=replace(m,valves=None);legacy=replace(s,valve_state=())
        y,rhs,end=d.interval(m,s,brake_capacity=None,fixed=fixed)
        z,prior,_=d.interval(old,legacy,brake_capacity=None,fixed=fixed)
        self.assertEqual(end(y,0.),s);n=rhs.coordinate_count
        rate=rhs(y);before=prior(z);power=m.valves.coil_power_W/m.valves.supply_efficiency
        self.assertAlmostEqual(rate[2*n+1]-before[2*n+1],-power/(m.electrical.gear.circuit.bus_capacity*s.circuit[1]))
        self.assertEqual(rate[-1],power)
        self.assertEqual(len(rhs.ledger_indices),len(prior.ledger_indices)+1)
        self.assertNotIn(len(y)-2,rhs.ledger_indices);self.assertNotIn(len(y)-3,rhs.ledger_indices)
        self.assertAlmostEqual(d.accounted(m,replace(s,valve_state=(0.,1.,7.)))-d.accounted(m,s),7.,places=8)
        off=replace(s,pneumatic_control=replace(s.pneumatic_control,powered=False))
        y,rhs,_=d.interval(m,off,brake_capacity=None,fixed=fixed);self.assertEqual(rhs(y)[-1],0.)

    def test_restart_preserves_lag_and_heat_exact_next_step(self):
        m,s,fixed=self.fixture();s=d.step(m,s,1e-6,brake_capacity=None,fixed=fixed)
        env=e.Environment(m.mechanical,());commands=[dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=None,isolated=True,pneumatic_control=asdict(s.pneumatic_control))]
        packed=restart.pack(m,env,h.State(s),commands,dt=1e-6,energy_reference=d.accounted(m,s))
        mm,ee,ss,*_=restart.unpack(json.dumps(packed));self.assertEqual((mm,ee,ss),(m,env,h.State(s)))
        self.assertEqual(d.step(m,s,1e-6,brake_capacity=None,fixed=fixed),d.step(mm,ss.drive,1e-6,brake_capacity=None,fixed=fixed))

    def test_lag_changes_actual_pressure_and_capacity_with_refinement(self):
        m,s,fixed=self.fixture();env=e.Environment(m.mechanical,());ends=[]
        for tol in (1e-7,1e-8):
            end,row=stiff.advance(m,env,h.State(s),.002,fixed=fixed,clutch_capacity=0.,brake_capacity=None,isolated=True,tolerance=tol,maximum_step=.0001)
            self.assertTrue(row['completed_interval']);self.assertLess(abs(row['energy_error_J']),1e-6)
            self.assertGreater(end.drive.valve_state[2],0.);self.assertLess(end.drive.circuit[1],s.circuit[1]);ends.append(end.drive)
        np.testing.assert_allclose(ends[0].valve_state,ends[1].valve_state,atol=1e-8,rtol=0)
        np.testing.assert_allclose(ends[0].pneumatic_state,ends[1].pneumatic_state,atol=1e-7,rtol=0)
        old=replace(m,valves=None);oldstate=replace(s,valve_state=())
        instant,row=stiff.advance(old,env,h.State(oldstate),.002,fixed=fixed,clutch_capacity=0.,brake_capacity=None,isolated=True,tolerance=1e-8,maximum_step=.0001)
        self.assertLess(pneu.gas(m.pneumatic.plant,ends[1].pneumatic_state)[2],pneu.gas(m.pneumatic.plant,instant.drive.pneumatic_state)[2])
        self.assertGreater(d.capacity_limits(m,ends[1].thermal_energy,(0.,None),ends[1].pneumatic_state)[1],d.capacity_limits(old,instant.drive.thermal_energy,(0.,None),instant.drive.pneumatic_state)[1])

    def test_faults_override_flow_areas_not_energy_or_state(self):
        p=pneu.Parameters();y=pneu.initial(p)
        _,closed=pneu.evaluate(p,y,pneu.Control(release=True),flow_fractions=(0.,1.))
        _,stuck=pneu.evaluate(p,y,pneu.Control(supply_stuck_open=True),flow_fractions=(0.,1.))
        self.assertEqual(closed['supply_flow_kg_s'],0.);self.assertGreater(stuck['supply_flow_kg_s'],0.)
        y[3]*=2
        _,vent=pneu.evaluate(p,y,pneu.Control(),flow_fractions=(0.,1.))
        _,blocked=pneu.evaluate(p,y,pneu.Control(exhaust_blocked=True),flow_fractions=(0.,1.))
        self.assertGreater(vent['vent_flow_kg_s'],0.);self.assertEqual(blocked['vent_flow_kg_s'],0.)

    def test_configuration_and_ownership_guards(self):
        m,s,fixed=self.fixture()
        with self.assertRaises(ValueError):replace(m,pneumatic=None)
        with self.assertRaises(ValueError):d.validate(m,replace(s,valve_state=()))
        with self.assertRaises(ValueError):d.validate(replace(m,valves=None),s)
        c=adapter.reference();c['pneumatic']=json.loads(json.dumps(asdict(pneu.Brake())));c['valves']=asdict(valve.Parameters())
        mm,_,ss,_=adapter.build(c);self.assertEqual(mm.valves,valve.Parameters());self.assertEqual(ss.drive.valve_state,(0.,1.,0.))


if __name__=='__main__':unittest.main()
