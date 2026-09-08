from dataclasses import replace
import math
import unittest
import numpy as np
from simulation.src.odm_sim import r13_world_orientation as m
from simulation.tests.test_r13_storage_chain import fixture


class WorldOrientationTests(unittest.TestCase):
    def test_arbitrary_chart_force_energy_momentum_covariance(self):
        rng=np.random.default_rng(131401)
        model, base=fixture((.3,-.4,-9.81))
        for _ in range(12):
            q=np.array(base.q); rot=rng.normal(size=3)*.5
            r,j=m.chain.spatial.rotation(rot); origin=rng.normal(size=3)*3
            for k in (0,3,6): q[k:k+3]=origin+r@q[k:k+3]
            q[9:12]=rot
            old=m.chain.consistent_state(model,q,rng.normal(size=len(q))*.03)
            world=m.from_chart(old); force=rng.normal(size=len(q))*.1
            chart_force=force.copy(); chart_force[9:12]=j.T@force[9:12]
            a=m.chain.evaluate(model,old,chart_force,check_contact=False)
            b=m.evaluate(model,world,force,check_contact=False)
            acceleration=a['acceleration'].copy()
            jdot=m.chain.spatial.rotation(rot.astype(complex)+1j*1e-25*np.array(old.v[9:12]))[1].imag/1e-25
            acceleration[9:12]=j@acceleration[9:12]+jdot@old.v[9:12]
            np.testing.assert_allclose(b['acceleration'],acceleration,rtol=2e-8,atol=2e-9)
            self.assertAlmostEqual(a['energy'],b['energy'],places=10)
            self.assertAlmostEqual(a['power'],b['power'],places=12)
            np.testing.assert_allclose(a['momenta'],b['momenta'],atol=2e-11,rtol=1e-12)
            self.assertLess(abs(b['energy_rate']-b['power']-b['constraint_power']),1e-10)

    def test_full_orientation_domain_and_quaternion_sign(self):
        model,base=fixture(); initial=m.from_chart(base)
        reference=m.evaluate(model,initial)
        for angle in (math.pi-1e-9,math.pi,math.pi+1e-9,2*math.pi,17*math.pi):
            quat=m.body.quat_from_axis_angle((1.,2.,3.),angle)
            r=np.asarray(m.body.quat_matrix(quat)); q=np.array(initial.q)
            for k in (0,3,6): q[k:k+3]=r@q[k:k+3]
            q[9:13]=quat
            s=replace(initial,q=tuple(map(float,q))); a=m.evaluate(model,s)
            q[9:13]*=-1; b=m.evaluate(model,replace(s,q=tuple(map(float,q))))
            np.testing.assert_allclose(a['acceleration'],b['acceleration'],atol=1e-12)
            self.assertAlmostEqual(a['energy'],reference['energy'],places=12)
            for k in (0,3,6,9):
                np.testing.assert_allclose(a['acceleration'][k:k+3],r@reference['acceleration'][k:k+3],atol=2e-9)

    def test_evolution_crosses_pi_without_chart_stop(self):
        model,base=fixture(); q=np.array(base.q); q[9:12]=(0.,0.,math.pi-1e-5)
        r,_=m.chain.spatial.rotation(q[9:12])
        for k in (0,3,6): q[k:k+3]=r@q[k:k+3]
        v=np.zeros(len(q)); v[11]=1.
        for k in (0,3,6): v[k:k+3]=np.cross((0.,0.,1.),q[k:k+3])
        # Build world state directly: the old chart deliberately rejects this pose.
        quat=m.body.quat_from_axis_angle((0.,0.,1.),math.pi-1e-5)
        world=m.State(tuple(map(float,(*q[:9],*quat,*q[12:]))),tuple(map(float,v)))
        a=m.evaluate(model,world); final=m.step(model,world,2e-5); b=m.evaluate(model,final)
        self.assertLess(final.q[9],0.)
        self.assertLess(abs(b['energy']-a['energy']-final.work-final.constraint_work),1e-9)
        np.testing.assert_allclose(a['momenta'],b['momenta'],atol=1e-9)

    def test_invalid_state_and_unresolved_step_rejected(self):
        model,s=fixture(); world=m.from_chart(s)
        with self.assertRaises(m.EnergyError): m.evaluate(model,replace(world,q=world.q[:9]+(2.,0.,0.,0.)+world.q[13:]))
        with self.assertRaises(m.EnergyError): m.step(model,world,1.)
        with self.assertRaises(m.EnergyError): m.evaluate(model,world,(0.,))


if __name__=='__main__': unittest.main()
