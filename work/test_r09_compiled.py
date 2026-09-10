from dataclasses import replace
import unittest
import numpy as np
from . import r09_compiled as fast
from . import r09_closed_reel_independent as fixed
from . import r09_moving_carrier as moving


class CompiledMaterialTests(unittest.TestCase):
    def test_seeded_reference_derivatives_energy_momentum_and_mobility(self):
        random=np.random.default_rng(419)
        for cells in (2,4,8,16,64,128):
            for _ in range(12):
                m=moving.Model(cells=cells,gravity=(0.,0.,-9.80665),viscosity=.01,dry_carrier_mass=30.+100*random.random())
                y=moving.initial(m,length=1.,stretch=1.02,speed=float(random.uniform(-.5,.5)),velocity=tuple(random.normal(size=3)))
                y[8:8+3*cells]+=random.normal(0,.001,3*cells)
                y[8+3*cells:8+6*cells]+=random.normal(0,.1,3*cells)
                fh=np.array((1.,2.,-.3));fb=np.array((-.5,.1,.2));drive=2.
                d,row=moving.evaluate(m,y,drive,fh,fb);r=fast.evaluate_raw(fast.parameters(m),y,fh,fb,drive,True)
                np.testing.assert_allclose(r[0],d,atol=1e-8,rtol=1e-10)
                self.assertAlmostEqual(r[1],row['accounted'],places=9)
                np.testing.assert_allclose(r[2],row['momentum'],atol=1e-12,rtol=1e-12)
                response=np.linalg.solve(row['matrix'],np.array((0.,0.,0.,1.)))
                np.testing.assert_allclose(r[4],response,atol=1e-12,rtol=1e-12)

    def test_fixed_derivative_and_trajectory_recovery(self):
        for speed in (.1,-.1):
            m=fixed.Model();y=fixed.initial(m,stretch=1.01,speed=speed);z=np.concatenate((np.zeros(6),y));a=fast.parameters(m)
            fh=np.array((1.,0.,0.));fb=np.zeros(3);dt=1e-5
            for _ in range(100):
                dy,row=fixed.evaluate(m,y,hook_force=fh);d,energy,*_=fast.evaluate_raw(a,z,fh,fb,0.,False)
                np.testing.assert_allclose(d[6:],dy,atol=1e-10,rtol=1e-10);self.assertAlmostEqual(energy,row['accounted'],places=12)
                y=fixed.step(m,y,dt,hook_force=fh)
                f=lambda s:fast.evaluate_raw(a,s,fh,fb,0.,False)[0]
                k1=f(z);k2=f(z+dt*k1/2);k3=f(z+dt*k2/2);k4=f(z+dt*k3)
                z+=dt*(k1+2*k2+2*k3+k4)/6
            np.testing.assert_allclose(z[6:],y,atol=1e-12,rtol=1e-10)

    def test_inventory_and_collapse_rejection(self):
        m=moving.Model();y=moving.initial(m);a=fast.parameters(m);zero=np.zeros(3)
        bad=y.copy();bad[6]=26.
        with self.assertRaises(ValueError):fast.evaluate_raw(a,bad,zero,zero,0.,True)
        bad=y.copy();bad[8:11]=bad[:3]
        with self.assertRaises(ValueError):fast.evaluate_raw(a,bad,zero,zero,0.,True)

    def test_one_owned_length_avoids_material_coordinate_cancellation(self):
        for length in (.1,7.71):
            m=fixed.Model(cells=16,ea=6000.);y=fixed.initial(m,length=length,stretch=1.01,speed=.1)
            derivative=fixed.evaluate(m,y)[0]
            compiled=fast.evaluate_raw(fast.parameters(m),np.concatenate((np.zeros(6),y)),np.zeros(3),np.zeros(3),0.,False)[0][6:]
            np.testing.assert_array_equal(compiled,derivative)


if __name__=='__main__':unittest.main()
