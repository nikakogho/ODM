from dataclasses import replace
import time
import unittest
import numpy as np
from simulation.scripts.r13_translating_carrier import State,step
from simulation.scripts.r13_radau_rotor import Model
from simulation.scripts import r13_monolithic_coulomb as fixed


class TranslatingCarrierTests(unittest.TestCase):
    def fixture(self,pinned=()):
        x=np.array([[.9,-.01,.1],[.9,.01,.1]])
        model=Model(np.array([.02]),np.full(2,.1),radius=1.,ea=100.,stiffness=5000.,mu=.2,pinned=pinned)
        return model,State(x,np.zeros_like(x),np.zeros(3),np.zeros(3),0.,100.)

    def test_fixed_carrier_recovers_previous_reference(self):
        model,state=self.fixture((0,1)); dt=.001
        old=fixed.step(model,state.positions,state.velocity,0.,100.,dt,torque=1.)
        new=step(model,state,2.,dt,torque=1.,fixed_carrier=True)
        self.assertAlmostEqual(new['state'].omega,old.omega,places=8)
        self.assertAlmostEqual(new['friction_heat_J'],old.friction_heat_J,places=9)
        self.assertLess(abs(new['energy_defect_J']),1e-9)
        np.testing.assert_array_equal(new['state'].carrier_position,0.)
        self.assertGreater(np.linalg.norm(new['carrier_translation_constraint_impulse_Ns']),0.)

    def test_free_carrier_exchanges_momentum_and_work(self):
        model,state=self.fixture(); result=step(model,state,2.,.001)
        self.assertGreater(np.linalg.norm(result['state'].carrier_velocity),0.)
        self.assertLess(np.linalg.norm(result['linear_momentum_defect_Ns']),1e-10)
        self.assertLess(abs(result['energy_defect_J']),1e-9)
        self.assertGreater(result['friction_heat_J'],0.)
        self.assertGreater(result['algorithmic_loss_J'],0.)
        self.assertGreater(np.linalg.norm(result['carrier_orientation_constraint_impulse_Nms']),0.)

    def test_galilean_translation_covariance(self):
        model,state=self.fixture(); dt=1e-4; boost=np.array([.3,-.2,.1])
        boosted=replace(state,velocity=state.velocity+boost,carrier_velocity=boost)
        a=step(model,state,2.,dt); b=step(model,boosted,2.,dt)
        np.testing.assert_allclose(b['state'].positions,a['state'].positions+dt*boost,atol=1e-10,rtol=0)
        np.testing.assert_allclose(b['state'].carrier_velocity,a['state'].carrier_velocity+boost,atol=1e-9,rtol=0)
        self.assertAlmostEqual(a['state'].omega,b['state'].omega,places=7)
        self.assertAlmostEqual(a['friction_heat_J'],b['friction_heat_J'],places=8)

    def test_replay_state_ownership_and_invalid_constraints(self):
        model,state=self.fixture(); a=step(model,state,2.,1e-4); first=a['state']
        b=step(model,first,2.,1e-4); replay=step(model,replace(first),2.,1e-4)
        np.testing.assert_array_equal(b['state'].positions,replay['state'].positions)
        np.testing.assert_array_equal(b['state'].carrier_velocity,replay['state'].carrier_velocity)
        self.assertEqual(b['state'].omega,replay['state'].omega)
        self.assertFalse(state.positions.flags.writeable)
        with self.assertRaises(ValueError): step(model,first,2.,1e-4,fixed_carrier=True)
        with self.assertRaises(ValueError): step(model,state,True,1e-4)
        with self.assertRaises(TimeoutError): step(model,state,2.,1e-4,deadline=time.perf_counter()-1)

    def test_external_force_is_on_common_body_solve(self):
        model,state=self.fixture(); force=np.array([1.,2.,-3.]); result=step(model,state,120.,1e-4,carrier_force=force,torque=.1)
        self.assertLess(np.linalg.norm(result['linear_momentum_defect_Ns']),1e-10)
        self.assertLess(abs(result['energy_defect_J']),1e-9)

    def test_uniform_gravity_preserves_relative_contact_motion(self):
        model,state=self.fixture(); gravity=np.array([0.,-9.81,0.]); mass=120.; dt=1e-4
        falling=replace(model,external_forces=model.mass[:,None]*gravity)
        a=step(model,state,mass,dt); b=step(falling,state,mass,dt,carrier_force=mass*gravity)
        np.testing.assert_allclose(b['state'].velocity,a['state'].velocity+dt*gravity,atol=1e-9,rtol=0)
        np.testing.assert_allclose(b['state'].carrier_velocity,a['state'].carrier_velocity+dt*gravity,atol=1e-9,rtol=0)
        np.testing.assert_allclose(b['state'].positions,a['state'].positions+dt*dt*gravity,atol=1e-11,rtol=0)
        self.assertAlmostEqual(a['state'].omega,b['state'].omega,places=7)
        self.assertAlmostEqual(a['friction_heat_J'],b['friction_heat_J'],places=8)

    def test_temporal_refinement_of_coupled_motion(self):
        model,initial=self.fixture(); finals=[]; losses=[]
        for count in (20,40,80):
            state=initial; loss=0.; heat=0.; work=0.; defects=[]
            for i in range(count):
                result=step(model,state,2.,.005/count,torque=.1); state=result['state']
                loss+=result['algorithmic_loss_J']; heat+=result['friction_heat_J']; work+=result['external_work_J']; defects.append(result['energy_defect_J'])
                self.assertLess(np.linalg.norm(result['linear_momentum_defect_Ns']),1e-9)
            self.assertLess(abs(sum(defects)),1e-8)
            finals.append(np.r_[state.positions.ravel(),state.velocity.ravel(),state.carrier_position,state.carrier_velocity,state.angle,state.omega])
            losses.append(loss)
        self.assertLess(np.linalg.norm(finals[2]-finals[1]),.7*np.linalg.norm(finals[1]-finals[0]))
        self.assertLess(losses[2],.7*losses[1]); self.assertLess(losses[1],.7*losses[0])


if __name__=='__main__': unittest.main()
