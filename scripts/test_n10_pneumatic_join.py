from dataclasses import replace,asdict
import json,unittest
import numpy as np
from scipy.integrate import solve_ivp
from scripts import n10_pneumatic as a,test_n10_thermal_feedback as fixture,n05_stiff_interval as stiff,variational_restart as restart,n04_model as adapter
from experiments import variational_electrical as d,variational_hybrid as h,variational_environment as e


class Tests(unittest.TestCase):
    def fixture(self):
        m,_=fixture.Tests().fixture()
        m=replace(m,pneumatic=a.Brake(plant=a.aggregate(a.Parameters(),2)))
        s=replace(d.initial(m),isolated=True)
        fixed=tuple(i for i in range(m.mechanical.size) if i not in (6,m.mechanical.size-2,m.mechanical.size-1))
        return m,s,fixed

    def test_physical_capacity_and_guarded_housing(self):
        m,s,fixed=self.fixture();cap=d.capacity_limits(m,s.thermal_energy,(0.,None),s.pneumatic_state)[1]
        self.assertAlmostEqual(cap,2*4595*.45*.079502,places=8)
        with self.assertRaisesRegex(ValueError,'fixed housing'):d.interval(m,s,brake_capacity=None)
        with self.assertRaisesRegex(ValueError,'physical'):h.select(m,s,(0.,145.),fixed=fixed)
        with self.assertRaisesRegex(ValueError,'fixed housing'):h.system(m,s)
        empty=list(s.pneumatic_state);empty[4]=.001;empty[5]=0.
        self.assertEqual(d.capacity_limits(m,s.thermal_energy,(0.,None),tuple(empty))[1],0.)

    def test_state_map_mass_energy_and_restart(self):
        m,s,fixed=self.fixture();env=e.Environment(m.mechanical,())
        y,rhs,finish=d.interval(m,s,brake_capacity=None,fixed=fixed)
        self.assertEqual(finish(y,0.),s)
        self.assertEqual(len(rhs.ledger_indices),24)
        # Three signed pneumatic ENERGY exports only; no mass in the heat ledger.
        self.assertNotIn(len(y)-4,rhs.ledger_indices)
        self.assertIn(len(y)-3,rhs.ledger_indices)
        commands=[dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=None,isolated=True,pneumatic_control=asdict(s.pneumatic_control))]
        blob=restart.pack(m,env,h.State(s),commands,dt=1e-6,energy_reference=d.accounted(m,s))
        mm,ee,ss,*_=restart.unpack(json.dumps(blob));self.assertEqual((mm,ee,ss),(m,env,h.State(s)))
        self.assertEqual(d.step(m,s,1e-6,brake_capacity=None,fixed=fixed),d.step(mm,ss.drive,1e-6,brake_capacity=None,fixed=fixed))

    def test_pressure_release_changes_actual_hold(self):
        m,s,fixed=self.fixture();load=fixture.Load(m.mechanical.size)
        held,row=stiff.advance(m,load,h.State(s),.002,fixed=fixed,clutch_capacity=0.,brake_capacity=None,isolated=True,tolerance=1e-8,maximum_step=.0002)
        self.assertEqual(held.drive.q[6],s.q[6]);self.assertEqual(held.modes[1],0)
        control=a.Control(release=True);p=d.pneumatic_plant(m,s.q)
        sol=solve_ivp(lambda t,y:a.evaluate(p,y,control)[0],(0.,.15),s.pneumatic_state,method='Radau',rtol=1e-9,atol=1e-12,max_step=.001)
        self.assertTrue(sol.success);released=replace(s,pneumatic_state=tuple(sol.y[:,-1]),pneumatic_control=control)
        self.assertEqual(d.capacity_limits(m,released.thermal_energy,(0.,None),released.pneumatic_state)[1],0.)
        moved,row=stiff.advance(m,load,h.State(released),.002,fixed=fixed,clutch_capacity=0.,brake_capacity=None,isolated=True,tolerance=1e-8,maximum_step=.0002)
        self.assertTrue(row['completed_interval']);self.assertGreater(moved.drive.q[6],released.q[6])
        self.assertLess(abs(row['energy_error_J']),1e-6);self.assertLess(row['pneumatic_mass_error_kg'],1e-10)

    def test_gravity_and_aggregate_mass_ownership(self):
        p=a.aggregate(a.Parameters(),2)
        self.assertEqual(p.reservoir_volume,a.Parameters().reservoir_volume)
        self.assertEqual(p.piston_mass,2*a.Parameters().piston_mass)
        for gravity in (-9.81,9.81):
            p=replace(p,piston_gravity=gravity);y=a.initial(p)
            dy,_=a.evaluate(p,y,a.Control(exhaust_blocked=True))
            np.testing.assert_allclose(dy,0.,atol=1e-9,rtol=0)

    def test_config_roundtrip_and_bad_control(self):
        c=adapter.reference();c['pneumatic']=json.loads(json.dumps(asdict(a.Brake())))
        m,_,s,_=adapter.build(c);self.assertEqual(len(s.drive.pneumatic_state),10)
        with self.assertRaises(ValueError):d.validate(m,replace(s.drive,pneumatic_control=None))
        c['pneumatic']['unowned_part']=1
        with self.assertRaises(ValueError):adapter.build(c)


if __name__=='__main__':unittest.main()
