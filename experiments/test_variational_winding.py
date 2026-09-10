from dataclasses import replace
import unittest
import numpy as np
from scipy.spatial.transform import Rotation
from . import variational_winding as w


class VariationalTests(unittest.TestCase):
    def state(self):
        m=w.Model();q,v=w.initial(m,stretch=1.003)
        q[:6]=(.2,-.1,.3,.1,.2,-.1);q[7:13]+=np.tile((.2,-.1,.3),2)
        v[:]=np.random.default_rng(3).normal(0,.1,m.size)
        return m,q,v

    def test_mass_positive_and_inventory_constant(self):
        m=w.Model()
        for length in (.1,1.,24.):
            q,v=w.initial(m,length=length);row=w.evaluate(m,q,v)
            np.testing.assert_allclose(row['mass'],row['mass'].T,atol=1e-14)
            self.assertGreater(np.min(np.linalg.eigvalsh(row['mass'])),0.)
            self.assertEqual(row['total_mass'],160.825)

    def test_kinetic_energy_matches_independent_physical_integrals(self):
        m,q,v=self.state();r,j=w.rotation(q[3:6]);omega=j@v[3:6];axis=r@np.array(m.axis)
        stored=m.total_length-q[6];mass=m.density*stored;alpha=m.diameter**2/(4*m.width*m.packing)
        radius=np.sqrt(m.core_radius**2+alpha*stored);jr=m.density*(m.core_radius**2*stored+.5*alpha*stored**2)
        expected=.5*m.dry_mass*(v[:3]@v[:3])+.5*omega@(r@np.diag(m.dry_inertia)@r.T)@omega
        center_v=v[:3]+np.cross(omega,r@np.array(m.drum_center));expected+=.5*mass*(center_v@center_v)
        expected+=.5*(jr/2+mass*m.width**2/12)*((omega@omega)-(omega@axis)**2)
        expected+=.5*(m.drum_axial_inertia+jr)*(omega@axis+v[6]/radius)**2
        expected+=.5*m.motor_axial_inertia*(omega@axis+v[-2])**2+.5*m.gear_axial_inertia*(omega@axis+v[-1])**2
        points=[q[:3]+r@np.array(m.outlet)]+[q[7+3*i:10+3*i] for i in range(m.cells)]
        velocities=[v[:3]+np.cross(omega,r@np.array(m.outlet))]+[v[7+3*i:10+3*i] for i in range(m.cells)]
        h=q[6]/m.cells
        for i in range(m.cells):
            gradient=(points[i+1]-points[i])/h
            for z,weight in ((0.,1/6),(.5,4/6),(1.,1/6)):
                material=(1-z)*velocities[i]+z*velocities[i+1]+(1-(i+z)/m.cells)*v[6]*gradient
                expected+=.5*m.density*h*weight*(material@material)
        expected+=.5*m.hook_mass*(velocities[-1]@velocities[-1])
        self.assertAlmostEqual(.5*v@w.mass(m,q)@v,expected,places=11)

    def test_gravity_acts_on_exact_total_mass(self):
        m,q,v=self.state();m=replace(m,gravity=(.2,-9.81,.3));row=w.evaluate(m,q,v);eps=1e-7
        hi=w.evaluate(m,q+eps*v,v+eps*row['acceleration']);lo=w.evaluate(m,q-eps*v,v-eps*row['acceleration'])
        np.testing.assert_allclose((hi['momentum']-lo['momentum'])/(2*eps),row['total_mass']*np.array(m.gravity),atol=2e-6)

    def test_complex_mass_and_potential_derivatives_against_real_differences(self):
        m,q,v=self.state();dm,du=w.derivatives(m,q);eps=1e-6
        for i in range(m.size):
            direction=np.eye(m.size)[i]*eps
            np.testing.assert_allclose(dm[:,:,i],(w.mass(m,q+direction)-w.mass(m,q-direction))/(2*eps),rtol=2e-5,atol=1e-7)
            self.assertAlmostEqual(du[i],(w.potential(m,q+direction)-w.potential(m,q-direction))/(2*eps),delta=2e-6)

    def test_closed_energy_linear_and_angular_momentum_rates(self):
        m,q,v=self.state();row=w.evaluate(m,q,v);eps=1e-6;acc=row['acceleration']
        self.assertLess(abs(row['energy_rate']),1e-10)
        lo=w.evaluate(m,q-eps*v,v-eps*acc);hi=w.evaluate(m,q+eps*v,v+eps*acc)
        for key in ('momentum','angular_momentum'):
            np.testing.assert_allclose((hi[key]-lo[key])/(2*eps),0.,atol=2e-7)

    def test_world_rotation_covariance(self):
        m,q,v=self.state();a=Rotation.from_rotvec((.2,-.3,.4)).as_matrix();z=q.copy();u=v.copy()
        r,j=w.rotation(q[3:6]);z[3:6]=Rotation.from_matrix(a@r).as_rotvec();_,jj=w.rotation(z[3:6])
        u[3:6]=np.linalg.solve(jj,a@j@v[3:6]);z[:3]=a@q[:3];u[:3]=a@v[:3]
        for i in range(m.cells):
            k=7+3*i;z[k:k+3]=a@q[k:k+3];u[k:k+3]=a@v[k:k+3]
        before=w.evaluate(m,q,v);after=w.evaluate(m,z,u)
        self.assertAlmostEqual(before['energy'],after['energy'],places=9)
        for key in ('momentum','angular_momentum'):np.testing.assert_allclose(after[key],a@before[key],atol=1e-11)

    def test_velocity_boost_has_total_mass_momentum_and_energy(self):
        m,q,v=self.state();boost=np.array((.3,.4,-.2));u=v.copy();u[:3]+=boost
        for i in range(m.cells):u[7+3*i:10+3*i]+=boost
        a=w.evaluate(m,q,v);b=w.evaluate(m,q,u)
        np.testing.assert_allclose(b['momentum']-a['momentum'],a['total_mass']*boost,atol=1e-12)
        self.assertAlmostEqual(b['energy']-a['energy'],boost@a['momentum']+.5*a['total_mass']*(boost@boost),places=10)

    def test_relative_motor_torque_has_carrier_reaction(self):
        m=w.Model(density=1e-9);q,v=w.initial(m);f=np.zeros(m.size);f[-2]=1.
        row=w.evaluate(m,q,v,f)
        self.assertLess(row['acceleration'][5],0.)
        self.assertGreater(row['acceleration'][-2],0.)
        self.assertAlmostEqual(row['energy_rate'],row['power'],places=12)

    def test_outlet_offset_changes_force_moment(self):
        m=w.Model(outlet=(0.,.2,0.));q,v=w.initial(m,stretch=1.01);_,du=w.derivatives(m,q)
        # T=60 N acts at y=.2 m, so the body's elastic moment is -12 Nm.
        self.assertAlmostEqual(-du[5],-12.,places=9)
        self.assertAlmostEqual(-du[0],60.,places=9)

    def test_invalid_state_and_rotation_chart_rejected(self):
        m=w.Model();q,v=w.initial(m);q[3]=np.pi
        with self.assertRaises(ValueError):w.evaluate(m,q,v)
        with self.assertRaises(ValueError):w.Model(axis=(0.,0.,2.))


if __name__=='__main__':unittest.main()
