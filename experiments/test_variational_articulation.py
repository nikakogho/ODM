import unittest
import numpy as np
from . import variational_winding as w,variational_ports as p


class ArticulationTests(unittest.TestCase):
    def state(self):
        m=w.Model(dry_mass=80.,lower_mass=80.,joint_stiffness=10.,outlet=(0.,.2,.1))
        q,v=w.initial(m,stretch=1.002);q[3:6]=(.1,.2,.1);q[13:16]=(-.2,.1,.1)
        v[:]=np.random.default_rng(78).normal(0,.1,m.size)
        return m,q,v

    def test_exact_joint_position_and_velocity(self):
        m,q,v=self.state();r,omega,origin,_,_=w.kinematics(m,q)
        lr,lo,center,velocity=w.lower_kinematics(m,q,r,omega,origin)
        upper=q[:3]+r@np.array(m.upper_joint);lower=center+lr@np.array(m.lower_joint)
        np.testing.assert_allclose(upper,lower,atol=1e-15)
        uv=v[:3]+np.cross(omega@v,r@np.array(m.upper_joint))
        lv=velocity@v+np.cross(lo@v,lr@np.array(m.lower_joint))
        np.testing.assert_allclose(uv,lv,atol=1e-15)

    def test_coupled_energy_mass_and_momentum(self):
        m,q,v=self.state();row=w.evaluate(m,q,v);eps=1e-7
        self.assertEqual(row['total_mass'],160.825);self.assertGreater(np.linalg.eigvalsh(row['mass']).min(),0.)
        self.assertLess(abs(row['energy_rate']),1e-10)
        hi=w.evaluate(m,q+eps*v,v+eps*row['acceleration']);lo=w.evaluate(m,q-eps*v,v-eps*row['acceleration'])
        for key in ('momentum','angular_momentum'):np.testing.assert_allclose((hi[key]-lo[key])/(2*eps),0.,atol=2e-6)

    def test_brake_impulse_acts_through_joint_and_preserves_momenta(self):
        m,q,v=self.state();v[6]=1.;before=w.evaluate(m,q,v)
        new,heat,_=p.impulse(m,q,v,'brake',10.,.001);after=w.evaluate(m,q,new)
        self.assertGreater(np.linalg.norm(new[13:16]-v[13:16]),0.)
        self.assertAlmostEqual(after['energy']+heat,before['energy'],places=9)
        for key in ('momentum','angular_momentum'):np.testing.assert_allclose(after[key],before[key],atol=2e-12)

    def test_invalid_principal_inertia_is_rejected(self):
        with self.assertRaises(ValueError):w.Model(dry_inertia=(1.,1.,10.))


if __name__=='__main__':unittest.main()
