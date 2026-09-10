from dataclasses import replace
import unittest
import numpy as np
from scripts import articulated_body as b


class BodyTests(unittest.TestCase):
    def model(self):return b.Model((b.Segment(-1,40.,(4.,5.,4.)),b.Segment(0,80.,(8.,9.,8.),(0.,-.3,0.),(0.,.3,0.),10.,2.)))

    def test_joint_position_and_velocity_exact_in_3d(self):
        m=self.model();q=np.array((.1,.2,.3,.1,-.2,.1,-.3,.1,.2));v=np.random.default_rng(5).normal(size=m.size)
        a,ja=b.point(m,q,0,m.segments[1].parent_joint);c,jc=b.point(m,q,1,m.segments[1].child_joint)
        np.testing.assert_allclose(a,c,atol=1e-15);np.testing.assert_allclose(ja@v,jc@v,atol=1e-14)
        x,j=b.point(m,q,1,(.1,.2,.3));numeric=(b.point(m,q+1e-6*v,1,(.1,.2,.3))[0]-b.point(m,q-1e-6*v,1,(.1,.2,.3))[0])/2e-6
        np.testing.assert_allclose(j@v,numeric,atol=1e-9)

    def test_common_translation_counts_each_segment_once(self):
        m=self.model();q=np.zeros(m.size);v=np.zeros(m.size);v[:3]=(.1,.2,.3);matrix=b.mass(m,q);np.linalg.cholesky(matrix)
        self.assertAlmostEqual(float(v@matrix@v),120.*(.1**2+.2**2+.3**2))

    def test_energy_power_and_internal_damping(self):
        m=replace(self.model(),gravity=(0.,0.,0.));q=np.random.default_rng(6).normal(0,.1,m.size);v=np.random.default_rng(7).normal(size=m.size);row=b.evaluate(m,q,v)
        self.assertGreater(row['heat_rate'],0.);self.assertLess(abs(row['power_balance']),1e-10)

    def test_invalid_tree_inertia_and_chart_rejected(self):
        with self.assertRaises(ValueError):b.Model((b.Segment(0,40.,(1.,1.,1.)),))
        with self.assertRaises(ValueError):b.Segment(-1,40.,(1.,1.,10.))
        m=self.model();q=np.zeros(m.size);q[3]=np.pi
        with self.assertRaises(ValueError):b.validate(m,q)

    def test_free_fall_and_no_spurious_joint_acceleration(self):
        m=self.model();q=np.zeros(m.size);v=np.zeros(m.size);row=b.evaluate(m,q,v)
        np.testing.assert_allclose(row['acceleration'][:3],m.gravity,atol=1e-12);np.testing.assert_allclose(row['acceleration'][3:],0.,atol=1e-12)

    def test_damped_articulation_refines_and_preserves_momenta(self):
        m=replace(self.model(),gravity=(0.,0.,0.));q0=np.random.default_rng(8).normal(0,.1,m.size);v0=np.random.default_rng(9).normal(0,.1,m.size);before=b.evaluate(m,q0,v0);results=[]
        for count,dt in ((10,.001),(20,.0005)):
            q=q0.copy();v=v0.copy();heat=0.
            for _ in range(count):q,v,increment=b.step(m,q,v,dt);heat+=increment
            after=b.evaluate(m,q,v);self.assertLess(abs(after['energy']+heat-before['energy']),1e-8)
            for key in ('momentum','angular_momentum'):np.testing.assert_allclose(after[key],before[key],atol=1e-9)
            results.append((q,v))
        for i in (0,1):np.testing.assert_allclose(results[0][i],results[1][i],atol=1e-9,rtol=0.)


if __name__=='__main__':unittest.main()
