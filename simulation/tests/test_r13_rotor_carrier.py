import unittest
from dataclasses import replace
import json
import numpy as np
from simulation.src.odm_sim import r13_rotor_carrier as m
from simulation.tests.test_r13_body_cable import fixture


class RotorCarrierTests(unittest.TestCase):
    def test_random_power_and_angular_momentum_identities(self):
        rng=np.random.default_rng(1302)
        for _ in range(1000):
            axes=rng.normal(size=(3,4)); axes/=np.linalg.norm(axes,axis=0)
            j=rng.uniform(.001,.01,4); w=rng.normal(size=4); omega=rng.normal(size=3)
            tau=rng.normal(size=4); external=rng.normal(size=3)
            locked=np.diag((2.,3.,4.))+(axes*j)@axes.T
            r=m.response(locked,omega,axes,j,w,tau,external)
            rate=locked@r['alpha']+axes@(j*r['spin_acceleration'])+np.cross(omega,r['momentum'])
            power=r['alpha']@r['momentum']+r['spin_acceleration']@(j*(w+axes.T@omega))
            self.assertLess(np.linalg.norm(rate-external),1e-12)
            self.assertLess(abs(power-external@omega-tau@w),1e-12)

    def test_no_rotors_exact_body_kernel(self):
        model,s=fixture(); got,rates,energy=m.body_derivative(model.body,s.body,(),(),(),gravity_enabled=False)
        self.assertEqual(got,m.b.body_derivative(model.body,s.body,gravity_enabled=False,air_drag_enabled=False))
        self.assertEqual(rates,()); self.assertEqual(energy,0.)

    def test_articulated_joint_acceleration_constraint(self):
        model,s=fixture(); rotors=(m.Rotor(.01),m.Rotor(.02,(1.,0.,0.),'lower'))
        r,rates,_=m.body_derivative(model.body,s.body,rotors,(10.,20.),(1.,-2.),gravity_enabled=False)
        kin=m.b._kinematics(model.body,s.body); d=r.derivative
        al,au=np.asarray(d[7:10]),np.asarray(d[20:23]); alph_l,alph_u=np.asarray(d[10:13]),np.asarray(d[23:26])
        gap=al+np.cross(alph_l,kin['rlj'])-au-np.cross(alph_u,kin['ruj'])
        self.assertLess(np.linalg.norm(gap),1e-12)

    def test_inconsistent_locked_inertia_rejected(self):
        with self.assertRaises(m.EnergyError): m.response(np.eye(3),np.zeros(3),np.array([[1.],[0.],[0.]]),[2.],[0.],[0.],np.zeros(3))

    def test_evolving_body_cable_rotors_preserve_total_momentum_and_work(self):
        from simulation.src.odm_sim import r13_body_cable as coupled
        from simulation.tests.test_r13_body_cable import momentum
        model,s=fixture(True)
        rotors=(m.Rotor(.01),m.Rotor(.02,(1.,0.,0.),'lower'),m.Rotor(.015,(0.,1.,0.)))
        model=replace(model,rotors=rotors)
        case=replace(model.body.cases[0],initial_common_omega_rad_per_s=(.2,.3,.4))
        s=replace(s,body=m.b.initial_state(model.body,case),rotor_angles=(0.,)*3,rotor_speeds=(20.,-30.,40.))
        def total(state):
            linear,angular=momentum(model,state); kin=m.b._kinematics(model.body,state.body)
            for r,w in zip(rotors,state.rotor_speeds):
                suffix='l' if r.segment=='lower' else 'u'
                angular+=np.asarray(m.b.rotate(kin['q'+suffix],r.axis))*r.inertia*w
            return linear,angular
        p0,l0=total(s); initial=coupled.evaluate(model,s)['energy']
        for _ in range(100): s=coupled.step(model,s,2e-6,rotor_torques=(1.,-.5,.3))
        p,l=total(s); final=coupled.evaluate(model,s)['energy']
        self.assertLess(np.linalg.norm(p-p0),1e-9); self.assertLess(np.linalg.norm(l-l0),1e-8)
        self.assertLess(abs(final+s.cable.heat+s.connector_heat+s.body_heat-s.constraint_work-s.rotor_work-initial),1e-8)
        doc=json.loads(json.dumps(coupled.snapshot(model,s))); restored=coupled.restore(model,doc)
        self.assertEqual(coupled.step(model,s,2e-6,rotor_torques=(1.,-.5,.3)),coupled.step(model,restored,2e-6,rotor_torques=(1.,-.5,.3)))


if __name__=='__main__': unittest.main()
