import unittest
import numpy as np
from simulation.scripts.r13_discrete_gradient_contact import forces
from simulation.src.odm_sim.r13_penalty_contact import evaluate


class DiscreteGradientContactTests(unittest.TestCase):
    def fixture(self):
        a=np.linspace(-.2,.2,9)
        x=np.column_stack((.0325*np.cos(a),.0325*np.sin(a),np.linspace(0,.003,9)))
        rest=np.linalg.norm(np.diff(x,axis=0),axis=1)/(1+40/2.5e6)
        return x,rest

    def test_random_work_identity_and_torque(self):
        rng=np.random.default_rng(131345); x,rest=self.fixture()
        for scale in (1e-8,1e-6,1e-4,.001):
            for _ in range(10):
                new=x+rng.normal(size=x.shape)*scale
                f=forces(x,new,rest,2.5e6,1e9,.0325)
                u0=sum(evaluate(x,rest,2.5e6,1e9,.0325)[1:3]); u1=sum(evaluate(new,rest,2.5e6,1e9,.0325)[1:3])
                self.assertLess(abs(u1-u0+np.sum(f*(new-x))),1e-8*max(1.,abs(u1-u0)))
                self.assertLess(abs(np.sum(np.cross(.5*(x+new),f),axis=0)[2]),1e-8)

    def test_zero_increment_recovers_force(self):
        x,rest=self.fixture()
        np.testing.assert_allclose(forces(x,x,rest,2.5e6,1e9,.0325),evaluate(x,rest,2.5e6,1e9,.0325)[0],rtol=1e-8,atol=1e-6)

    def test_tiny_increment_is_continuous(self):
        x,rest=self.fixture(); f0=forces(x,x,rest,2.5e6,1e9,.0325)
        direction=np.random.default_rng(41).normal(size=x.shape)
        for size in (1e-12,1e-14,1e-16):
            value=forces(x,x+size*direction,rest,2.5e6,1e9,.0325)
            self.assertLess(np.max(abs(value-f0)),1e10*size+1e-6)

    def test_colored_tangent_matches_individual_columns(self):
        from simulation.scripts.r13_discrete_gradient_step import tangent
        x,rest=self.fixture(); new=x+np.random.default_rng(17).normal(size=x.shape)*1e-6
        for h in (1e-8,1e-10):
            band=tangent(x,new,rest,2.5e6,1e9,.0325,step_size=h)
            for col in range(x.size):
                d=np.zeros(x.size); d[col]=h; d=d.reshape(x.shape)
                expected=(forces(x,new+d,rest,2.5e6,1e9,.0325)-forces(x,new-d,rest,2.5e6,1e9,.0325)).ravel()/(2*h)
                actual=np.zeros(x.size)
                for row in range(max(0,col-5),min(x.size,col+6)): actual[row]=band[5+row-col,col]
                np.testing.assert_array_equal(actual,expected)

    def test_time_reversal_symmetry(self):
        x,rest=self.fixture(); new=x+np.random.default_rng(7).normal(size=x.shape)*1e-5
        np.testing.assert_allclose(forces(x,new,rest,2.5e6,1e9,.0325),forces(new,x,rest,2.5e6,1e9,.0325),rtol=1e-9,atol=1e-7)

    def test_implicit_step_energy_and_exact_restart(self):
        from simulation.scripts.r13_discrete_gradient_step import step
        x,rest=self.fixture(); v=np.zeros_like(x); mass=np.full(len(x),.01)
        args=(rest,mass,2.5e6,1e9,.0325,0.,1e-6,np.zeros_like(x),1e-5)
        initial=sum(evaluate(x,rest,2.5e6,1e9,.0325)[1:3]); original=x.copy()
        for _ in range(3): x,v,*_=step(x,v,*args,pinned=(0,len(x)-1))
        saved=(x.copy(),v.copy())
        for _ in range(3): x,v,*_=step(x,v,*args,pinned=(0,len(x)-1))
        xr,vr=saved
        for _ in range(3): xr,vr,*_=step(xr,vr,*args,pinned=(0,len(x)-1))
        final=sum(evaluate(x,rest,2.5e6,1e9,.0325)[1:3])+.5*np.sum(mass[:,None]*v*v)
        self.assertLess(abs(final-initial),1e-8)
        np.testing.assert_array_equal(x,xr); np.testing.assert_array_equal(v,vr)
        np.testing.assert_array_equal(x[[0,-1]],original[[0,-1]])


if __name__=='__main__': unittest.main()
