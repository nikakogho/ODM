import time
import unittest
import numpy as np
from simulation.scripts.r13_monolithic_coulomb import step
from simulation.scripts.r13_radau_rotor import Model


class MonolithicCoulombTests(unittest.TestCase):
    def fixture(self):
        x=np.array([[.9,-.01,0.],[.9,.01,0.]])
        model=Model(np.array([.02]),np.ones(2),radius=1.,ea=100.,stiffness=5000.,mu=.2,pinned=(0,1))
        return model,x,np.zeros_like(x)

    def test_loaded_static_stick_without_regularization_creep(self):
        model,x,v=self.fixture(); original=x.copy()
        result=step(model,x,v,0.,0.,.01,torque=1.)
        self.assertLess(abs(result.omega),1e-9)
        self.assertLess(abs(result.friction_heat_J),1e-10)
        self.assertLess(abs(result.energy_defect_J),1e-10)
        np.testing.assert_array_equal(x,original)

    def test_sliding_and_stopping_do_not_spuriously_reverse(self):
        model,x,v=self.fixture()
        result=step(model,x,v,0.,100.,.01,torque=1.)
        self.assertAlmostEqual(result.omega,96.,places=7)
        self.assertLess(abs(result.energy_defect_J),1e-9)
        stopped=step(model,x,v,0.,100.,.2)
        self.assertLess(abs(stopped.omega),1e-8)
        self.assertAlmostEqual(stopped.friction_heat_J+stopped.algorithmic_loss_J,10.,places=7)
        self.assertGreater(stopped.algorithmic_loss_J,9.99)

    def test_numerical_loss_is_separate_and_refines(self):
        model,x,v=self.fixture(); losses=[]; heats=[]
        for count in (10,20,40):
            w=100.; angle=0.; loss=0.; heat=0.
            for i in range(count):
                result=step(model,x,v,angle,w,.1/count)
                w=result.omega; angle=result.angle; loss+=result.algorithmic_loss_J; heat+=result.friction_heat_J
            self.assertAlmostEqual(w,10.,places=6); losses.append(loss); heats.append(heat)
            self.assertAlmostEqual(heat+loss,9.9,places=6)
        self.assertAlmostEqual(losses[0]/losses[1],2.,places=5)
        self.assertAlmostEqual(losses[1]/losses[2],2.,places=5)
        self.assertLess(heats[0],heats[-1])

    def test_free_limit_replay_and_failure_ownership(self):
        model,x,v=self.fixture(); model.mu=0.
        first=step(model,x,v,0.,3.,.001,torque=.1)
        second=step(model,first.positions,first.velocity,first.angle,first.omega,.001,torque=.1)
        replay=step(model,first.positions.copy(),first.velocity.copy(),first.angle,first.omega,.001,torque=.1)
        np.testing.assert_array_equal(second.positions,replay.positions); self.assertEqual(second.omega,replay.omega)
        self.assertAlmostEqual(second.omega,3.1,places=9)
        with self.assertRaises(TimeoutError): step(model,x,v,0.,0.,.01,deadline=time.perf_counter()-1)
        with self.assertRaises(ValueError): step(model,x,v,0.,0.,0.)

    def test_moving_cable_converges_to_independent_sliding_reference(self):
        from simulation.tests.test_r13_continuous_rotor_contact import ContinuousRotorTests
        model,y=ContinuousRotorTests().fixture(); model.epsilon=1e-8
        x,v,w=model.unpack(y); duration=1e-8
        reference,_=model.step(y,0.,duration,lambda t:.1,rtol=1e-11)
        errors=[]
        for count in (1,2,4):
            xx=x.copy(); vv=v.copy(); angle=y[2*x.size]; spin=w
            for i in range(count):
                result=step(model,xx,vv,angle,spin,duration/count,torque=.1)
                self.assertLess(abs(result.energy_defect_J),1e-9)
                xx,vv,angle,spin=result.positions,result.velocity,result.angle,result.omega
            errors.append(np.max(abs(np.r_[xx.ravel(),vv.ravel(),angle,spin]-reference[:-2])))
        self.assertLess(errors[1],errors[0]/1.5); self.assertLess(errors[2],errors[1]/1.5)

    def test_axial_rotation_covariance_with_external_force(self):
        from dataclasses import replace
        from simulation.tests.test_r13_continuous_rotor_contact import ContinuousRotorTests
        model,y=ContinuousRotorTests().fixture(); x,v,w=model.unpack(y)
        force=np.tile([.2,-.3,.1],(len(x),1)); model=replace(model,external_forces=force)
        angle=.47; Q=np.array([[np.cos(angle),-np.sin(angle),0.],[np.sin(angle),np.cos(angle),0.],[0.,0.,1.]])
        first=step(model,x,v,0.,w,1e-8,torque=.1)
        rotated=replace(model,external_forces=force@Q.T)
        second=step(rotated,x@Q.T,v@Q.T,0.,w,1e-8,torque=.1)
        np.testing.assert_allclose(second.positions,first.positions@Q.T,atol=1e-11,rtol=0)
        np.testing.assert_allclose(second.velocity,first.velocity@Q.T,atol=1e-8,rtol=0)
        self.assertAlmostEqual(second.omega,first.omega,places=8)
        self.assertLess(abs(first.energy_defect_J),1e-9)

    def test_invalid_numeric_and_budget_inputs_rejected(self):
        model,x,v=self.fixture()
        for kwargs in ({'dt':True},{'dt':float('nan')},{'dt':-1.},{'dt':.1,'max_calls':True},{'dt':.1,'tolerance':0.}):
            with self.subTest(kwargs=kwargs),self.assertRaises(ValueError): step(model,x,v,0.,0.,**kwargs)


if __name__=='__main__': unittest.main()
