import unittest
from dataclasses import replace
import numpy as np
from scripts import twin_articulated as t
from experiments import variational_winding as w


class ArticulatedTwinTests(unittest.TestCase):
    def model(self):
        person=t.body.Model((t.body.Segment(-1,80.,(2.,2.,2.)),t.body.Segment(0,40.,(1.,1.,1.),(0.,-.2,0.),(0.,.2,0.),10.,2.)),(0.,0.,0.));cable=t.twin.Model(w.Model(cells=1,person_mass=0.,dry_mass=40.,ea=100.));straps=(t.harness.Strap((.1,0.,0.),0,(.1,0.,0.),.4,100.,2.),t.harness.Strap((-.1,0.,0.),1,(-.1,.4,0.),.4,100.,2.));return t.Model(cable,person,straps,backend='compiled')

    def test_one_person_mass_and_no_unused_coordinates(self):
        m=self.model();q,v=t.initial(m);velocity=np.array((.3,-.2,.1));v[:3]=velocity
        for i in (0,1):v[m.cable.indices(i)[7:10]]=velocity
        v[m.cable.size:m.cable.size+3]=velocity;expected=160+2*(m.cable.mechanical.density*m.cable.mechanical.total_length+m.cable.mechanical.hook_mass)
        self.assertAlmostEqual(.5*v@t.mass(m,q)@v,.5*expected*(velocity@velocity),places=11);self.assertGreater(np.min(np.linalg.eigvalsh(t.mass(m,q))),0.)
        with self.assertRaises(ValueError):replace(m,cable=t.twin.Model(replace(m.cable.mechanical,person_mass=120.)))

    def test_reciprocal_strap_gradient_and_momentum(self):
        m=self.model();q,v=t.initial(m);q[m.cable.size+3:m.cable.size+6]=(.1,.05,0.);force,heat,u=t.loads(m,q,v);numeric=np.zeros(m.size)
        for i in range(m.size):
            delta=np.zeros(m.size);delta[i]=1e-6;numeric[i]=-(t.loads(m,q+delta,v)[2]-t.loads(m,q-delta,v)[2])/2e-6
        np.testing.assert_allclose(force,numeric,atol=1e-8,rtol=1e-8);row=t.evaluate(m,q,v);rate=t.evaluate(m,q,row['acceleration'])
        np.testing.assert_allclose(rate['momentum'],0.,atol=1e-10);np.testing.assert_allclose(rate['angular_momentum'],0.,atol=1e-10)

    def test_short_dynamics_energy_and_refinement(self):
        m=self.model();q,v=t.initial(m,stretch=1.001);initial=t.evaluate(m,q,v);ends=[]
        for dt,count in ((1e-5,10),(5e-6,20)):
            x=q.copy();speed=v.copy();heat=0.
            for _ in range(count):x,speed,h=t.step(m,x,speed,dt);heat+=h
            row=t.evaluate(m,x,speed);self.assertLess(abs(row['energy']+heat-initial['energy']),1e-8)
            for key in ('momentum','angular_momentum'):np.testing.assert_allclose(row[key],initial[key],atol=1e-10)
            ends.append((x,speed))
        for i in (0,1):np.testing.assert_allclose(ends[0][i],ends[1][i],atol=1e-9,rtol=0.)


if __name__=='__main__':unittest.main()
