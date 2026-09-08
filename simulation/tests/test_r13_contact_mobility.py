from dataclasses import replace
import unittest
import numpy as np
from simulation.src.odm_sim import r13_contact_mobility as m
from simulation.src.odm_sim import r12_contact_events as reference
from simulation.src.odm_sim import r13_rotor_carrier as rotor
from simulation.tests.test_r13_body_cable import fixture


class ContactMobilityTests(unittest.TestCase):
    def test_fixed_carrier_recovers_exact_three_rotor_solver(self):
        rng=np.random.default_rng(1303); drive=reference.prior.Drive()
        static=(drive.clutch_static,drive.limiter_static,drive.brake)
        kinetic=(drive.clutch_kinetic,drive.limiter_kinetic,drive.brake)
        for _ in range(200):
            w=tuple(map(float,rng.normal(size=3)*10)); torque=tuple(map(float,rng.normal(size=3)))
            expected=reference.step(drive,reference.prior.State(omega=w),torque,.01,brake_fraction=1.)
            got=m.advance(np.diag(1/np.asarray(drive.inertias)),w,torque,reference.B,static,kinetic,.01)
            self.assertLess(np.max(abs(got['velocity']-expected.omega)),1e-9)
            self.assertLess(abs(sum(got['heat'])-expected.clutch_heat-expected.limiter_heat-expected.brake_heat),1e-9)

    def test_articulated_brake_impulse_changes_carrier_and_preserves_joint(self):
        model,s=fixture(); model=replace(model,rotors=(rotor.Rotor(.02),)); s=replace(s,rotor_angles=(0.,),rotor_speeds=(10.,))
        mass,mobility,constraint,v=m.operators(model,s); incidence=np.zeros((13,1)); incidence[12,0]=1.
        got=m.advance(mobility,v,np.zeros(13),incidence,(2.,),(2.,),.2); new=got['velocity']
        self.assertLess(np.linalg.norm(constraint@new),1e-10)
        self.assertLess(abs(.5*new@mass@new+sum(got['heat'])-.5*v@mass@v),1e-10)
        self.assertGreater(np.linalg.norm(new[9:12]),0.)
        # Relative motor/brake generalized impulses have no external carrier
        # angular component: generalized total spatial momentum stays fixed.
        initial=mass@v; final=mass@new
        kin=m.body._kinematics(model.body,s.body); delta=final-initial
        angular=delta[3:6]+delta[9:12]+np.cross(kin['pl'],delta[:3])+np.cross(kin['pu'],delta[6:9])
        self.assertLess(np.linalg.norm(angular),1e-10)
        self.assertLess(np.linalg.norm(new[12:]),1e-9)

    def test_bad_mobility_is_not_treated_as_damping(self):
        with self.assertRaises(m.EnergyError): m.advance(-np.eye(2),(1.,2.),(0.,0.),np.eye(2),(1.,1.),(1.,1.),.1)

    def test_random_articulated_contacts_energy_and_semigroup(self):
        model,s=fixture(); model=replace(model,rotors=tuple(rotor.Rotor(j) for j in (.002,.004,.01)))
        s=replace(s,rotor_angles=(0.,)*3,rotor_speeds=(0.,)*3)
        mass,mobility,constraint,_=m.operators(model,s); incidence=np.zeros((15,3)); incidence[12:]=reference.B
        rng=np.random.default_rng(1331)
        for _ in range(200):
            v=mobility@mass@rng.normal(size=15); force=rng.normal(size=15)
            args=(incidence,(2.,1.,3.),(1.5,.8,3.))
            full=m.advance(mobility,v,force,*args,.01)
            half=m.advance(mobility,v,force,*args,.005); split=m.advance(mobility,half['velocity'],force,*args,.005)
            residual=.5*full['velocity']@mass@full['velocity']-.5*v@mass@v+sum(full['heat'])-full['external_work']
            self.assertLess(abs(residual),1e-9)
            self.assertLess(np.max(abs(full['velocity']-split['velocity'])),1e-9)
            self.assertLess(abs(sum(full['heat']-half['heat']-split['heat'])),1e-9)
            self.assertLess(np.linalg.norm(constraint@full['velocity']),1e-10)


if __name__=='__main__': unittest.main()
