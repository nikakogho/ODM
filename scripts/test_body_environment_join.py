"""Environmental forces enter the articulated equations and energy once."""
import unittest
from dataclasses import replace
import numpy as np
from scripts import body_winding_join as body,body_drive_join as drive,test_body_drive_join as fixture
from experiments import variational_environment as env


class EnvironmentJoinTests(unittest.TestCase):
    def model(self):
        m=fixture.DriveBodyTests().model();mm=m.mechanical.mechanical
        spring=env.Spring(env.Point('upper',(.1,.1,0.)),env.Point('hook'),.8,80.,2.)
        return replace(m,mechanical=replace(m.mechanical,cable_environment=env.Environment(mm,(spring,))))

    def test_disabled_exact_and_wrong_model_rejected(self):
        m=fixture.DriveBodyTests().model();q,v=body.initial(m.mechanical)
        empty=replace(m.mechanical,cable_environment=env.Environment(m.mechanical.mechanical))
        for a,b in zip(body.environment(m.mechanical,q,v)[:3],body.environment(empty,q,v)[:3]):np.testing.assert_array_equal(a,b)
        with self.assertRaises(ValueError):replace(empty,cable_environment=env.Environment(replace(empty.mechanical,ea=101.)))

    def test_environment_force_matches_complete_potential_gradient(self):
        m=self.model().mechanical;q,v=body.initial(m);q[3:6]=(.1,.2,-.1)
        conservative=replace(m,straps=tuple(replace(s,damping=0.) for s in m.straps),cable_environment=replace(m.cable_environment,springs=tuple(replace(s,damping=0.) for s in m.cable_environment.springs)))
        force=body.environment(conservative,q,v)[0];numeric=np.zeros(m.size)
        for k in range(m.size):
            delta=np.zeros(m.size);delta[k]=1e-6
            numeric[k]=-(body.environment(conservative,q+delta,v)[2]-body.environment(conservative,q-delta,v)[2])/2e-6
        np.testing.assert_allclose(force,numeric,atol=3e-8,rtol=1e-8)

    def test_actual_current_energy_momentum_and_refinement(self):
        m=self.model();start=drive.initial(m,mode='clutch',stretch=1.001);energy=drive.accounted(m,start);before=body.evaluate(m.mechanical,start.q,start.v);ends=[]
        for dt,count in ((1e-5,10),(5e-6,20)):
            s=start
            for _ in range(count):s=drive.step(m,s,dt,request=-10.)
            self.assertLess(abs(drive.accounted(m,s)-energy),1e-7)
            after=body.evaluate(m.mechanical,s.q,s.v)
            for key in ('momentum','angular_momentum'):np.testing.assert_allclose(after[key],before[key],atol=1e-9)
            self.assertGreater(s.environment_heat,0.);ends.append(s)
        for key in ('q','v','circuit'):np.testing.assert_allclose(getattr(ends[0],key),getattr(ends[1],key),atol=1e-8,rtol=0.)

    def test_world_reaction_is_external_not_false_momentum_conservation(self):
        m=self.model().mechanical;spring=env.Spring(env.Point('world',(1.,0.,0.)),env.Point('hook'),0.,100.)
        m=replace(m,straps=(),cable_environment=env.Environment(m.mechanical,(spring,)));q,v=body.initial(m);q[7:10]+=(.1,.2,.3)
        row=body.evaluate(m,q,v);rate=body.evaluate(m,q,row['acceleration']);position,_=env.point(m.mechanical,q[:m.mechanical.size],spring.b);force=-100.*(position-np.array((1.,0.,0.)))
        np.testing.assert_allclose(rate['momentum'],force,atol=1e-9);np.testing.assert_allclose(rate['angular_momentum'],np.cross(position,force),atol=1e-9)


if __name__=='__main__':unittest.main()
