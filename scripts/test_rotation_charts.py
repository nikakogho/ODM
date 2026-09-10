import unittest
import numpy as np
from scripts import rotation_charts as c,articulated_body as b
from experiments import variational_winding as w


class ChartTests(unittest.TestCase):
    def test_orientation_and_angular_velocity_are_preserved(self):
        q=np.array((3.5,.2,-.1));v=np.array((.1,.2,.3));new,rate,events=c.rechart(q,v,(0,));r,j=w.rotation(q);nr,nj=w.rotation(new)
        np.testing.assert_allclose(r,nr,atol=1e-14);np.testing.assert_allclose(j@v,nj@rate,atol=1e-14);self.assertEqual(len(events),1)

    def test_rotating_winding_energy_is_unchanged(self):
        m=w.Model(person_mass=120.);q,v=w.initial(m,stretch=1.001);q[3:6]=(3.5,.1,.2);q[-5:-2]=(-.2,3.6,.1);v[:]=np.random.default_rng(11).normal(0,.1,m.size)
        new,rate,_=c.rechart(q,v,(3,m.size-5))
        self.assertAlmostEqual(float(w.kinetic(m,q,v)),float(w.kinetic(m,new,rate)),places=10);self.assertAlmostEqual(float(w.potential(m,q)),float(w.potential(m,new)),places=10)

    def test_articulated_positions_and_velocities_are_unchanged(self):
        m=b.Model((b.Segment(-1,40.,(4.,5.,4.)),b.Segment(0,80.,(8.,9.,8.),(0.,-.3,0.),(0.,.3,0.))))
        q=np.zeros(m.size);q[3:6]=(3.5,0.,0.);q[6:9]=(0.,3.4,0.);v=np.random.default_rng(9).normal(size=m.size);new,rate,_=c.rechart(q,v,(3,6))
        for a,z in zip(b.frames(m,q),b.frames(m,new)):
            np.testing.assert_allclose(a[2],z[2],atol=1e-14);np.testing.assert_allclose(a[3]@v,z[3]@rate,atol=1e-14)

    def test_invalid_or_singular_chart_is_rejected(self):
        with self.assertRaises(ValueError):c.rechart(np.array((2*np.pi,0.,0.)),np.zeros(3),(0,))
        with self.assertRaises(ValueError):c.rechart(np.zeros(6),np.zeros(6),(0,1))


if __name__=='__main__':unittest.main()
