import unittest
from dataclasses import replace
import numpy as np
from scripts import body_winding_join as j,articulated_body as b
from experiments import variational_winding as w


class JoinedTests(unittest.TestCase):
    def model(self):
        person=b.Model((b.Segment(-1,40.,(4.,5.,4.)),b.Segment(0,80.,(8.,9.,8.),(0.,-.3,0.),(0.,.3,0.),10.,2.)),gravity=(0.,0.,0.))
        return j.Model(w.Model(cells=1,ea=100.,dry_mass=40.),person,(j.Strap((.2,0.,.1),0,(.1,.1,0.),.3,100.,2.),j.Strap((-.2,0.,-.1),1,(-.1,0.,0.),.8,150.,3.)))

    def test_mass_once_and_reject_duplicate_person(self):
        m=self.model();q,v=j.initial(m);shift=np.array((.2,-.1,.3));v[:3]=shift;v[7:10]=shift;v[m.mechanical.size:m.mechanical.size+3]=shift
        row=j.evaluate(m,q,v);expected=160.+m.mechanical.hook_mass+m.mechanical.density*m.mechanical.total_length
        self.assertAlmostEqual(float(v@row['mass']@v),expected*float(shift@shift),places=10)
        with self.assertRaises(ValueError):replace(m,mechanical=replace(m.mechanical,person_mass=120.))
        with self.assertRaises(ValueError):replace(m,person=replace(m.person,gravity=(0.,-9.81,0.)))

    def test_strap_force_is_negative_energy_gradient(self):
        m=self.model();m=replace(m,straps=tuple(replace(s,damping=0.) for s in m.straps));q,v=j.initial(m);q[3:6]=(.1,.2,-.1);q[m.mechanical.size+3:]=(.1,-.1,.2,-.2,.1,.1)
        force,heat,u,loads=j.straps(m,q,v);numeric=np.zeros(m.size)
        for k in range(m.size):
            delta=np.zeros(m.size);delta[k]=1e-6;numeric[k]=-(j.straps(m,q+delta,v)[2]-j.straps(m,q-delta,v)[2])/2e-6
        np.testing.assert_allclose(force,numeric,atol=2e-8,rtol=1e-8);self.assertEqual(heat,0.);self.assertGreater(min(loads),0.)

    def test_reciprocal_straps_preserve_spatial_momenta(self):
        m=self.model();q,v=j.initial(m);row=j.evaluate(m,q,v);rate=j.evaluate(m,q,row['acceleration'])
        np.testing.assert_allclose(rate['momentum'],0.,atol=1e-10);np.testing.assert_allclose(rate['angular_momentum'],0.,atol=1e-10)
        self.assertGreater(np.linalg.norm(row['acceleration'][m.mechanical.size:]),1e-3)

    def test_slack_and_fast_unloading_are_passive(self):
        m=self.model();q,v=j.initial(m);v[m.mechanical.size+1]=100.
        force,heat,_,loads=j.straps(m,q,v);self.assertGreaterEqual(heat,0.);self.assertEqual(loads,(0.,0.))
        slack=replace(m,straps=tuple(replace(s,rest=10.) for s in m.straps));force,heat,u,loads=j.straps(slack,q,v)
        np.testing.assert_array_equal(force,0.);self.assertEqual((heat,u,loads),(0.,0.,(0.,0.)))

    def test_coupled_short_dynamics_refine_and_conserve(self):
        m=self.model();q0,v0=j.initial(m,stretch=1.001);before=j.evaluate(m,q0,v0);out=[]
        for count,dt in ((10,1e-5),(20,5e-6)):
            q=q0.copy();v=v0.copy();heat=0.
            for _ in range(count):q,v,h,work=j.step(m,q,v,dt);heat+=h;self.assertEqual(work,0.)
            row=j.evaluate(m,q,v);self.assertLess(abs(row['energy']+heat-before['energy']),1e-8)
            np.testing.assert_allclose(row['momentum'],before['momentum'],atol=1e-9);np.testing.assert_allclose(row['angular_momentum'],before['angular_momentum'],atol=1e-9);out.append((q,v))
        for k in (0,1):np.testing.assert_allclose(out[0][k],out[1][k],atol=1e-8,rtol=0.)


if __name__=='__main__':unittest.main()
