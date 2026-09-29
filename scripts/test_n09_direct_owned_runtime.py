import unittest
from dataclasses import replace
import numpy as np
from experiments import variational_winding as w,variational_compiled as compiled,variational_ports as ports
from scripts import variational_dissipation as dissip


def fixture(cells=3):
    radius=.0455;pitch=.0055;start=-.1975;rh=np.hypot(radius,pitch/(2*np.pi));L=8.;S=20.-L
    m=w.Model(cells=cells,core_radius=radius,width=.4,diameter=.005,total_length=20.,axis=(0.,1.,0.),
        winding_pitch=pitch,winding_start_axial=start,winding_radial=(1.,0.,0.),winding_reference_length=L,winding_reserve_turns=4.,
        outlet=(radius,start+pitch*S/(2*np.pi*rh),0.),carriage_mass=.692,carriage_center=(.1,.2,0.),
        carriage_slope=(0.,-pitch/(2*np.pi*rh),0.),carriage_reference_length=L,gravity=(0.,-9.81,0.),traverse_rotor_inertia=.00003,traverse_rotor_ratio=1.1)
    q,v=w.initial(m,length=L,stretch=1.005);return m,q,v


class Tests(unittest.TestCase):
    def test_owned_mass_scalar_energy_and_compiled_acceleration(self):
        m,q,v=fixture();rng=np.random.default_rng(9110);q[3:6]=[.12,-.08,.1];v=rng.normal(size=m.size)*.05
        w.validate(m,q,v);p=compiled.parameters(m);M=w.mass(m,q);fast=compiled.mass(p,q)
        np.testing.assert_allclose(fast,M,atol=1e-10,rtol=1e-10)
        self.assertAlmostEqual(.5*v@M@v,w.kinetic(m,q,v),places=10)
        self.assertGreater(np.linalg.eigvalsh(M)[0],0.)
        f=rng.normal(size=m.size);reference=w.evaluate(m,q,v,f);actual,_=compiled.evaluate_raw(p,q,v,f)
        np.testing.assert_allclose(actual,reference['acceleration'],atol=2e-8,rtol=2e-8)
        for i in (3,4,5,6):
            z=q.astype(complex);z[i]+=1e-25j
            np.testing.assert_allclose(compiled.mass(p,z).imag/1e-25,w.mass(m,z).imag/1e-25,atol=1e-8,rtol=1e-8)

    def test_moving_takeoff_jacobian_and_passive_force_parity(self):
        m,q,v=fixture();q[3:6]=[.12,-.08,.1];v[:7]=[.1,.2,.3,.2,.1,-.1,.3]
        _,_,_,points,maps=w.kinematics(m,q);expected=np.zeros_like(maps[0])
        for i in range(m.size):
            z=q.astype(complex);z[i]+=1e-25j;expected[:,i]=w.kinematics(m,z)[3][0].imag/1e-25
        np.testing.assert_allclose(maps[0],expected,atol=1e-12)
        p=dissip.Parameters(strain_viscosity=20.)
        reference=dissip.evaluate_reference(m,q,v,p);fast=dissip.evaluate(m,q,v,p)
        for a,b in zip(reference,fast):np.testing.assert_allclose(a,b,atol=1e-9,rtol=1e-10)
        self.assertLessEqual(fast[0]@v,1e-12);self.assertAlmostEqual(fast[0]@v+fast[1]+fast[2],0.,places=9)

    def test_material_shaft_mapping_and_capacity_reject(self):
        m,q,v=fixture();v[6]=.2;v[-1]=v[6]/ports.radius(m,q[6]);p=ports.Sticking(m,q,v,clutch=True)
        z=p.q.copy();z[np.flatnonzero(p.active==6)[0]]+=.03
        out=p.expand(z);self.assertAlmostEqual(out[-1]-q[-1],.03/ports.radius(m,q[6]),places=11)
        self.assertEqual(w.radius_alpha(m),0.)
        bad=q.copy();bad[6]=19.5
        with self.assertRaises(ValueError):w.validate(m,bad)
        with self.assertRaises(ValueError):replace(m,outlet=(0.,0.,0.))


if __name__=='__main__':unittest.main()
