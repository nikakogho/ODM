import unittest
from dataclasses import replace
import numpy as np
from scripts import twin_environment as te,two_drive_circuit as d,twin_winding as t
from scripts import test_two_drive_circuit as fixture
from experiments import variational_environment as e


class TwinEnvironmentTests(unittest.TestCase):
    def model(self):
        m=fixture.TwoDriveTests().model();lines=tuple(e.Environment(m.mechanical.component(i),(e.Spring(e.Point('upper',(.1,.1*i,.1)),e.Point('hook'),.8,20.+10*i,1.),)) for i in (0,1))
        common=(e.Spring(e.Point('upper',(.1,.2,0.)),e.Point('person',(.2,0.,0.)),.1,30.,2.),)
        return replace(m,environment=te.Environment(m.mechanical,lines,common))

    def test_disabled_parity_and_ownership_rejections(self):
        m=fixture.TwoDriveTests().model();empty=te.Environment(m.mechanical,tuple(e.Environment(m.mechanical.component(i)) for i in (0,1)));s=d.initial(m)
        self.assertEqual(d.step(m,s,1e-5),d.step(replace(m,environment=empty),s,1e-5))
        with self.assertRaises(ValueError):replace(empty,lines=(empty.lines[1],empty.lines[0]))
        common=e.Spring(e.Point('upper'),e.Point('person'),0.,10.)
        with self.assertRaises(ValueError):replace(empty,lines=(replace(empty.lines[0],springs=(common,)),empty.lines[1]))
        with self.assertRaises(ValueError):replace(empty,common_springs=(e.Spring(e.Point('upper'),e.Point('hook'),0.,10.),))
        with self.assertRaises(ValueError):d.validate(m,replace(s,environment_heat=-1.))

    def test_force_gradient_and_once_only_common_spring(self):
        m=self.model();q,v=t.initial(m.mechanical);q[3:6]=(.1,-.1,.05)
        force,heat,u=m.environment.evaluate(q,v);numeric=np.zeros(len(q))
        for k in range(len(q)):
            delta=np.zeros(len(q));delta[k]=1e-6
            numeric[k]=-(m.environment.potential(q+delta)-m.environment.potential(q-delta))/2e-6
        np.testing.assert_allclose(force,numeric,atol=2e-8,rtol=1e-8);self.assertEqual(heat,0.)
        common=replace(m.environment,lines=tuple(e.Environment(m.mechanical.component(i)) for i in (0,1)))
        index=m.mechanical.indices(0);f,h,u=common.common_springs[0].evaluate(m.mechanical.component(0),q[index],v[index]);expected=np.zeros(len(q));expected[index]=f
        np.testing.assert_array_equal(common.evaluate(q,v)[0],expected);self.assertEqual(common.potential(q),u)

    def test_shared_current_energy_momenta_and_refinement(self):
        m=self.model();s=d.initial(m,stretch=1.001);energy=d.accounted(m,s);before=t.evaluate(m.mechanical,np.array(s.q),np.array(s.v));ends=[]
        for dt,count in ((1e-5,10),(5e-6,20)):
            state=s
            for _ in range(count):state=d.step(m,state,dt,(-10.,20.))
            self.assertLess(abs(d.accounted(m,state)-energy),1e-7);self.assertGreater(state.environment_heat,0.)
            after=t.evaluate(m.mechanical,np.array(state.q),np.array(state.v))
            for key in ('momentum','angular_momentum'):np.testing.assert_allclose(after[key],before[key],atol=1e-9)
            ends.append(state)
        for key in ('q','v','circuit'):np.testing.assert_allclose(getattr(ends[0],key),getattr(ends[1],key),atol=1e-7,rtol=0.)

    def test_external_world_reaction(self):
        m=self.model();lines=tuple(e.Environment(m.mechanical.component(i)) for i in (0,1));spring=e.Spring(e.Point('world',(1.,2.,3.)),e.Point('person'),0.,10.)
        environment=te.Environment(m.mechanical,lines,(spring,));q,v=t.initial(m.mechanical);force,_,_=environment.evaluate(q,v)
        acceleration=t.evaluate(m.mechanical,q,v,force)['acceleration'];rates=t.evaluate(m.mechanical,q,acceleration);position,_=e.point(m.mechanical.component(0),q[m.mechanical.indices(0)],spring.b);physical=-10*(position-np.array(spring.a.position))
        np.testing.assert_allclose(rates['momentum'],physical,atol=1e-9);np.testing.assert_allclose(rates['angular_momentum'],np.cross(position,physical),atol=1e-9)


if __name__=='__main__':unittest.main()
