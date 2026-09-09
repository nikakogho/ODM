from dataclasses import replace
import math
import random
import unittest
import numpy as np
from scipy.linalg import expm
from simulation.src.odm_sim import r08_geared_circuit as g


class GearedCircuitTests(unittest.TestCase):
    def test_passive_matrix_symmetric_part(self):
        m=g.Model()
        for isolated in (False,True):
            for connected in (False,True):
                for dump in (False,True):
                    _,a,_=g.network(m,.6,2,connected=connected,dump=dump,isolated=isolated)
                    self.assertLessEqual(max(np.linalg.eigvalsh((a+a.T)/2)),1e-12)

    def test_1000_random_step_balances_and_housing_reactions(self):
        rng=random.Random(808)
        for _ in range(1000):
            m=g.Model(ratio=rng.uniform(2,40),output_inertia=rng.uniform(.002,.1))
            s=g.State(current=rng.uniform(-20,20),motor_omega=rng.uniform(-100,100),
                      output_omega=rng.uniform(-5,5),mesh_deflection=rng.uniform(-.02,.02))
            load=rng.uniform(-20,20); dt=1e-5
            b=g.step(m,s,rng.uniform(-.4,.4),load,dt,contactor=rng.choice((True,False)),
                     motor_isolated=rng.choice((True,False)),force_dump=rng.choice((True,False)))
            self.assertAlmostEqual(g.accounted(m,b),g.accounted(m,s),delta=2e-8)
            angular=m.circuit.inertia*(b.motor_omega-s.motor_omega)+m.output_inertia*(b.output_omega-s.output_omega)
            self.assertAlmostEqual(angular+b.housing_impulse+load*dt,0,delta=1e-12)
            self.assertAlmostEqual(b.mesh_deflection-s.mesh_deflection,b.motor_angle/m.ratio-b.output_angle,delta=1e-15)

    def test_no_duplicate_reflected_motor_energy(self):
        m=g.Model(ratio=20); a=g.State(); b=replace(a,motor_omega=100,output_omega=5)
        self.assertAlmostEqual(g.inventory(m,b)-g.inventory(m,a),.5*m.circuit.inertia*100**2+.5*m.output_inertia*5**2)

    def test_exact_equilibrium(self):
        s=g.State(); self.assertEqual(g.coordinates(g.step(g.Model(),s,0,0,1e-4)).tolist(),g.coordinates(s).tolist())

    def test_loaded_static_equilibrium_analytic_torque_ratio(self):
        m=g.Model(); c=m.circuit; load=2.
        current=load/(m.ratio*c.kt)
        # DC equilibrium includes battery sag and inverter conversion.
        resistance=c.motor_resistance+c.esc_resistance
        duty=resistance*current/50
        ocv=50+c.battery_resistance*duty*current
        s=g.State(current=current,mesh_deflection=load/m.mesh_stiffness,bus=50,ocv=ocv)
        b=g.step(m,s,duty,load,1e-6)
        self.assertAlmostEqual(b.motor_omega,0,delta=1e-13)
        self.assertAlmostEqual(b.output_omega,0,delta=1e-13)
        self.assertAlmostEqual(b.current,current,delta=1e-10)

    def test_independent_exponential_refinement(self):
        m=g.Model(); s=g.State(motor_omega=10,output_omega=-.2,mesh_deflection=.01)
        mass,a,f=g.network(m,.1,.3,connected=True,dump=False,isolated=False)
        augmented=np.zeros((7,7)); augmented[:6,:6]=np.linalg.solve(mass,a); augmented[:6,6]=np.linalg.solve(mass,f)
        exact=(expm(augmented*.02)@np.r_[g.coordinates(s),1])[:6]
        errors=[]
        for dt in (1e-4,5e-5,2.5e-5):
            b=s
            for _ in range(round(.02/dt)): b=g.step(m,b,.1,.3,dt)
            errors.append(float(np.linalg.norm(g.coordinates(b)-exact)))
        self.assertGreater(errors[0]/errors[1],3.9); self.assertGreater(errors[1]/errors[2],3.9)
        self.assertLess(errors[2],1e-5)

    def test_sustained_small_electrical_increments_do_not_drift(self):
        m=g.Model(); s=g.State(); reference=g.accounted(m,s); maximum=0.
        dt=5e-5
        for tick in range(40000):
            s=g.step(m,s,.15*min(1.,tick*dt/.1),1.,dt)
            maximum=max(maximum,abs(g.accounted(m,s)-reference))
        self.assertLess(maximum,1e-5)

    def test_isolation_preserves_current_then_dissipates(self):
        m=g.Model(); s=g.State(current=10)
        b=g.step(m,s,1,0,1e-4,motor_isolated=True)
        self.assertGreater(b.current,0); self.assertLess(b.current,10)
        self.assertGreater(b.snubber_heat,0); self.assertEqual(b.esc_heat,0)
        self.assertAlmostEqual(g.accounted(m,s),g.accounted(m,b),delta=2e-8)

    def test_contactor_is_not_motor_isolation(self):
        m=g.Model(); s=g.State(current=10)
        a=g.step(m,s,.5,0,1e-4,contactor=False)
        b=g.step(m,s,.5,0,1e-4,motor_isolated=True)
        self.assertNotEqual(a.current,b.current); self.assertLess(a.bus,s.bus)

    def test_bms_latches(self):
        m=g.Model(); s=g.State(bus=48)
        m=replace(m,circuit=replace(m.circuit,discharge_limit=10))
        a=g.step(m,s,0,0,1e-4); self.assertTrue(a.bms_open)
        b=g.step(m,replace(a,bus=50),0,0,1e-4); self.assertTrue(b.bms_open)
        self.assertEqual(b.battery_heat,0)

    def test_gear_transmits_and_backdrives(self):
        m=g.Model(); s=g.State(output_omega=5)
        b=g.step(m,s,0,0,1e-4,motor_isolated=True)
        self.assertGreater(b.motor_omega,0); self.assertLess(b.output_omega,s.output_omega)

    def test_invalid_models(self):
        for key in ('ratio','output_inertia','mesh_stiffness','mesh_damping','output_viscous'):
            for value in (-1,float('nan'),True):
                with self.subTest(key=key,value=value),self.assertRaises(ValueError): g.Model(**{key:value})

    def test_invalid_states_commands_and_resolution(self):
        m=g.Model()
        for state,duty,dt in ((g.State(bus=100),0,1e-4),(g.State(current=math.nan),0,1e-4),
                              (g.State(mesh_heat=-1),0,1e-4),(g.State(),2,1e-4),(g.State(),0,.01)):
            with self.assertRaises(ValueError): g.step(m,state,duty,0,dt)
        with self.assertRaises(ValueError): g.step(m,g.State(),0,0,1e-4,contactor=1)

    def test_deterministic_restart_coordinates_and_ledgers(self):
        from dataclasses import asdict
        import json
        m=g.Model(); a=g.State()
        for _ in range(50): a=g.step(m,a,.1,.3,1e-4)
        b=g.State(**json.loads(json.dumps(asdict(a))))
        for _ in range(50):
            a=g.step(m,a,.1,.3,1e-4); b=g.step(m,b,.1,.3,1e-4)
        self.assertEqual(a,b)

if __name__=='__main__': unittest.main()
