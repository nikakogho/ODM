import unittest
import numpy as np
from simulation.scripts.r1304_exact_dry_rotor import advance
from simulation.scripts.r13_monolithic_coulomb import step
from simulation.scripts.r13_radau_rotor import Model


class ExactDryRotorTests(unittest.TestCase):
    def test_closed_form_stop_hold_and_reversal(self):
        stopped=advance(0.,10.,1.,0.,2.,4.)
        self.assertEqual(stopped['omega'],8.); self.assertEqual(stopped['angle'],9.)
        stopped=advance(0.,10.,10.,0.,2.,4.)
        self.assertEqual(stopped['stop_times_s'],[5.]); self.assertEqual(stopped['angle'],25.)
        self.assertEqual(stopped['heat_J'],100.)
        hold=advance(0.,0.,2.,3.,2.,4.); self.assertEqual(hold['angle'],0.)
        reverse=advance(0.,2.,2.,-6.,2.,4.)
        self.assertAlmostEqual(reverse['omega'],-1.6); self.assertEqual(len(reverse['stop_times_s']),1)

    def test_randomized_exact_energy_and_composition(self):
        rng=np.random.default_rng(1304)
        for _ in range(200):
            w,tau=rng.uniform(-10,10,2); inertia,capacity=rng.uniform(.1,5,2); duration=float(rng.uniform(.01,2))
            result=advance(0.,float(w),duration,float(tau),float(inertia),float(capacity))
            self.assertAlmostEqual(.5*inertia*(result['omega']**2-w*w)+result['heat_J']-result['work_J'],0.,delta=1e-10)
            a=advance(0.,float(w),duration/2,float(tau),float(inertia),float(capacity))
            b=advance(a['angle'],a['omega'],duration/2,float(tau),float(inertia),float(capacity))
            self.assertAlmostEqual(result['angle'],b['angle'],delta=1e-12)
            self.assertAlmostEqual(result['omega'],b['omega'],delta=1e-12)

    def test_solver_trajectory_converges_to_independent_reference(self):
        x=np.array([[.9,-.01,0.],[.9,.01,0.]])
        model=Model(np.array([.02]),np.ones(2),radius=1.,ea=100.,stiffness=5000.,mu=.2,pinned=(0,1))
        errors=[]
        for dt in (.001,.0005,.00025):
            angle=0.; omega=10.; heat=0.; loss=0.; exact_angle=0.; exact_omega=10.; exact_heat=0.; max_error=0.
            for duration,torque in ((.04,1.),(.08,-3.),(.12,0.)):
                for _ in range(round(duration/dt)):
                    result=step(model,x,np.zeros_like(x),angle,omega,dt,torque=torque,tolerance=1e-10,solver='banded')
                    angle,omega=result.angle,result.omega; heat+=result.friction_heat_J; loss+=result.algorithmic_loss_J
                    ref=advance(exact_angle,exact_omega,dt,torque,.002,1.8)
                    exact_angle,exact_omega=ref['angle'],ref['omega']; exact_heat+=ref['heat_J']
                    max_error=max(max_error,abs(angle-exact_angle))
            errors.append((max_error,abs(heat-exact_heat),loss))
        for coarse,fine in zip(errors,errors[1:]):
            for a,b in zip(coarse,fine): self.assertLess(b,.6*a)
        self.assertLess(errors[-1][0],.01)

    def test_invalid_inputs(self):
        for kwargs in ({'duration':-1.},{'inertia':0.},{'capacity':-1.},{'omega':float('nan')}):
            values=dict(angle=0.,omega=1.,duration=1.,torque=1.,inertia=1.,capacity=1.); values.update(kwargs)
            with self.assertRaises(ValueError): advance(**values)
