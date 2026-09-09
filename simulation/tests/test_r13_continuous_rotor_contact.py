import unittest
import numpy as np
from simulation.scripts import r13_continuous_rotor_contact as f
from simulation.scripts.r13_radau_rotor import Model


class ContinuousRotorTests(unittest.TestCase):
    def fixture(self):
        a=np.linspace(-.2,.2,5); x=np.column_stack((.0324*np.cos(a),.0324*np.sin(a),np.linspace(0.,.002,5)))
        rest=np.linalg.norm(np.diff(x,axis=0),axis=1)/(1+40/2.5e6)
        model=Model(rest,np.full(5,.01),epsilon=1e-4)
        y=np.r_[x.ravel(),np.random.default_rng(5).normal(size=x.size)*.001,.01,.02,0.,0.]
        return model,y

    def test_instantaneous_power_identity(self):
        model,y=self.fixture(); x,v,w=model.unpack(y)
        c=f.evaluate(x,v,w,model.rest,model.stiffness,model.radius,model.mu,model.epsilon)
        self.assertLess(abs(np.sum(c[0]*v)+c[1]*w+c[2]),1e-12)

    def test_full_analytic_jacobian(self):
        model,y=self.fixture(); torque=lambda t:.1; J=model.jac(0.,y,torque).toarray(); n=15
        for column in range(len(y)):
            h=1e-9 if column<n else 1e-8
            plus=y.copy(); minus=y.copy(); plus[column]+=h; minus[column]-=h
            expected=(model.rhs(0.,plus,torque)-model.rhs(0.,minus,torque))/(2*h)
            error=np.max(abs(expected-J[:,column]))/max(1.,np.max(abs(expected)))
            self.assertLess(error,2e-5,msg=f'column {column}: {error}')

    def test_free_rotor_macro_restart(self):
        x=np.array([[2.,0.,0.],[2.,0.,1.]])
        model=Model(np.ones(1),np.ones(2),pinned=(0,1)); y=np.r_[x.ravel(),np.zeros(6),0.,0.,0.,0.]
        torque=lambda t:.1
        first,_=model.step(y,0.,.001,torque); final,_=model.step(first,.001,.001,torque); resumed,_=model.step(first.copy(),.001,.001,torque)
        np.testing.assert_array_equal(final,resumed)
        self.assertAlmostEqual(final[13],.1/.002*.002)
        self.assertLess(abs(model.energy(final)+final[-2]-final[-1]-model.energy(y)),1e-12)

    def test_invalid_parameters_and_pinned_state_rejected(self):
        for mass in (np.array([0.,1.]),np.array([float('nan'),1.])):
            with self.assertRaises(ValueError): Model(np.ones(1),mass)
        model,y=self.fixture(); model.pinned=(0,)
        with self.assertRaises(ValueError): model.step(y,0.,1e-4,lambda t:0.)


if __name__=='__main__': unittest.main()
