from dataclasses import replace,asdict
import json,unittest
import numpy as np
from scipy.integrate import solve_ivp
from scripts import n10_thermal as thermal,test_n10_runtime as fixture,n05_stiff_interval as stiff,variational_restart as restart,n04_model as adapter
from experiments import variational_electrical as d,variational_hybrid as h,variational_environment as e


class Tests(unittest.TestCase):
    def fixture(self):
        m,s=fixture.Tests().fixture();m=replace(m,thermal=thermal.Parameters())
        return m,replace(d.initial(m),q=s.q,v=s.v,isolated=True)

    def test_allocation_owns_heat_once_excludes_environment(self):
        for count in (10,12):
            for i in range(count):
                generated=np.zeros(count);generated[i]=7.
                self.assertEqual(sum(thermal.allocate(generated)),0. if i==9 else 7.)

    def test_analytic_constant_power_cooling_and_no_cooling(self):
        for g in (0.,2.):
            p=thermal.Parameters(capacity_J_K=(10.,)*9,conductance_W_K=(g,)*9)
            generated=np.zeros(12);generated[0]=5.
            def rhs(t,y):return np.concatenate(thermal.rates(p,y[:9],generated))
            end=solve_ivp(rhs,(0.,20.),np.zeros(18),rtol=1e-10,atol=1e-12).y[:,-1]
            exact=100. if g==0 else 5.*10./g*(1-np.exp(-g*20./10.))
            self.assertAlmostEqual(end[0],exact,places=8)
            self.assertAlmostEqual(end[0]+end[9],100.,places=9)

    def test_signed_cooling_for_cold_initial_body(self):
        p=thermal.Parameters();stored=np.zeros(9);stored[0]=-p.capacity_J_K[0]*5.
        rates,cooling=thermal.rates(p,stored,np.zeros(10))
        self.assertGreater(rates[0],0.);self.assertLess(cooling[0],0.)
        self.assertAlmostEqual(rates[0]+cooling[0],0.)

    def test_repeated_duty_carries_thermal_history(self):
        p=thermal.Parameters(capacity_J_K=(10.,)*9,conductance_W_K=(2.,)*9)
        state=np.zeros(18);exact=0.;generated_total=0.
        for power,duration in [(20.,2.),(0.,3.)]*20:
            generated=np.zeros(10);generated[8]=power
            def rhs(t,y):return np.concatenate(thermal.rates(p,y[:9],generated))
            state=solve_ivp(rhs,(0.,duration),state,rtol=1e-10,atol=1e-12).y[:,-1]
            exact=power*5.+(exact-power*5.)*np.exp(-duration/5.)
            generated_total+=power*duration
            self.assertAlmostEqual(state[7],exact,places=8)
            self.assertAlmostEqual(state[7]+state[16],generated_total,places=8)
        self.assertGreater(state[7],0.)

    def test_cold_runtime_keeps_signed_heat_import(self):
        m,s=self.fixture();env=e.Environment(m.mechanical,())
        s=replace(s,thermal_energy=(-700.,)+(0.,)*8)
        fixed=tuple(i for i in range(m.mechanical.size) if i not in (6,m.mechanical.size-2,m.mechanical.size-1))
        end,row=stiff.advance(m,env,h.State(s),.001,fixed=fixed,clutch_capacity=0.,brake_capacity=0.,isolated=True,tolerance=1e-8)
        self.assertTrue(row['completed_interval']);self.assertLess(end.drive.thermal_export[0],0.)
        np.testing.assert_allclose(d.thermal_balance(m,end.drive),d.thermal_balance(m,s),atol=1e-7,rtol=0)

    def test_common_runtime_partition_refinement_and_exact_restart(self):
        m,s=self.fixture();env=e.Environment(m.mechanical,())
        fixed=tuple(i for i in range(m.mechanical.size) if i not in (6,m.mechanical.size-2,m.mechanical.size-1))
        finals=[]
        for tol in (1e-7,1e-8):
            end,row=stiff.advance(m,env,h.State(s),.002,fixed=fixed,clutch_capacity=0.,brake_capacity=0.,isolated=True,tolerance=tol,maximum_step=.0002)
            self.assertTrue(row['completed_interval']);self.assertLess(abs(row['energy_error_J']),1e-6)
            self.assertLess(row['thermal_partition_error_J'],1e-7)
            np.testing.assert_allclose(d.thermal_balance(m,end.drive),0.,atol=1e-7,rtol=0)
            self.assertGreater(end.drive.thermal_energy[0],0.);self.assertGreater(end.drive.thermal_energy[8],0.)
            finals.append(end)
        np.testing.assert_allclose(finals[0].drive.thermal_energy,finals[1].drive.thermal_energy,atol=1e-7,rtol=0)
        schedule=[dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=0.,isolated=True)]
        blob=restart.pack(m,env,finals[1],schedule,dt=1e-6,energy_reference=d.accounted(m,s))
        mm,ee,ss,*_=restart.unpack(json.dumps(blob))
        self.assertEqual((m,env,finals[1]),(mm,ee,ss))
        self.assertEqual(d.step(m,finals[1].drive,1e-6,fixed=fixed),d.step(mm,ss.drive,1e-6,fixed=fixed))

    def test_temperature_not_double_counted_or_reset_on_isolation(self):
        m,s=self.fixture();hot=replace(s,thermal_energy=(10.,)*9,thermal_export=(2.,)*9)
        self.assertEqual(d.accounted(m,s),d.accounted(m,hot))
        y,rhs,finish=d.interval(m,hot,isolated=True)
        self.assertEqual(finish(y,0.),hot)
        self.assertEqual(len(rhs.ledger_indices),21)
        self.assertEqual(len(rhs.ledger_positive_indices),12)
        n=rhs.coordinate_count;heat_end=2*n+15
        self.assertTrue(all(i not in rhs.ledger_indices for i in range(heat_end,heat_end+9)))

    def test_config_and_bad_state(self):
        c=adapter.reference();c['thermal']=json.loads(json.dumps(asdict(thermal.Parameters())))
        m,env,s,_=adapter.build(c)
        self.assertEqual(s.drive.thermal_energy,(0.,)*9)
        for kwargs in ({'capacity_J_K':(0.,)*9},{'conductance_W_K':(-1.,)*9},{'ambient_K':0.},{'capacity_J_K':(1.,)}):
            with self.assertRaises(ValueError):thermal.Parameters(**kwargs)
        for bad in ((),(float('nan'),)*9,(-1e9,)*9):
            with self.assertRaises(ValueError):d.validate(m,replace(s.drive,thermal_energy=bad))


if __name__=='__main__':unittest.main()
