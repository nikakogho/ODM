import unittest,copy
from dataclasses import replace
import numpy as np
from scripts import body_joint_cone as cone,body_winding_join as joined,body_drive_join as drive,articulated_model_inputs as inputs
from scripts import test_body_drive_join as fixture


class JointConeTests(unittest.TestCase):
    def fixture(self,damping=2.):
        m=fixture.DriveBodyTests().model();limit=cone.Cone(1,(0.,1.,0.),(0.,1.,0.),.2,100.,damping)
        m=replace(m,mechanical=replace(m.mechanical,joint_cones=(limit,),backend='compiled'));s=drive.initial(m);q=np.array(s.q);n=m.mechanical.mechanical.size;q[n+6:n+9]=(.4,.1,0.)
        return m,replace(s,q=tuple(q)),limit

    def test_force_gradient_passivity_and_internal_momentum(self):
        m,s,limit=self.fixture();n=m.mechanical.mechanical.size;person=m.mechanical.person;q=np.array(s.q[n:]);v=np.zeros(person.size);v[6]=.3
        f,h,u,_=cone.evaluate(person,q,v,replace(limit,damping=0.));numeric=np.zeros(person.size)
        for k in range(person.size):
            z=np.zeros(person.size);z[k]=1e-6;numeric[k]=-(cone.evaluate(person,q+z,v,limit)[2]-cone.evaluate(person,q-z,v,limit)[2])/2e-6
        np.testing.assert_allclose(f,numeric,atol=1e-8,rtol=1e-8)
        damped,heat,_,_=cone.evaluate(person,q,v,limit);self.assertGreater(heat,0.);self.assertAlmostEqual(float((damped-f)@v)+heat,0.,places=13)
        row=cone.body.evaluate(person,q,np.zeros(person.size),damped);zero=cone.body.evaluate(person,q,np.zeros(person.size));rate=cone.body.evaluate(person,q,row['acceleration']-zero['acceleration'])
        np.testing.assert_allclose(rate['momentum'],0.,atol=1e-12);np.testing.assert_allclose(rate['angular_momentum'],0.,atol=1e-12)

    def test_free_inside_cone_and_invalid_or_ambiguous_geometry(self):
        m,s,limit=self.fixture();person=m.mechanical.person;q=np.zeros(person.size);v=q.copy();f,h,u,row=cone.evaluate(person,q,v,limit);np.testing.assert_array_equal(f,0.);self.assertEqual(h+u,0.);self.assertFalse(row['active'])
        for kwargs in (dict(segment=0),dict(angle=0.),dict(parent_axis=(2.,0.,0.)),dict(stiffness=-1.)):
            with self.assertRaises(ValueError):replace(limit,**kwargs)
        # Opposing orientations each stay inside their own chart.
        q[3]=np.pi/2;q[6]=-np.pi/2
        with self.assertRaises(ValueError):cone.evaluate(person,q,v,limit)

    def test_joined_drive_energy_and_refinement(self):
        m,s,_=self.fixture();energy=drive.accounted(m,s);ends=[]
        for dt,count in ((1e-5,10),(5e-6,20)):
            state=s
            for _ in range(count):state=drive.step(m,state,dt,request=-10.)
            self.assertLess(abs(drive.accounted(m,state)-energy),1e-7);ends.append(state)
        for key in ('q','v','circuit'):np.testing.assert_allclose(getattr(ends[0],key),getattr(ends[1],key),atol=1e-8,rtol=0.)

    def test_v2_roundtrip_and_explicit_legacy_no_cones(self):
        m,_,_=self.fixture();provenance={key:dict(status='assumed',source='Synthetic mechanical law test') for key in inputs.SECTIONS};doc=inputs.document(m,'cone',provenance);parsed,_=inputs.parse(inputs.common.canonical(doc).encode());self.assertEqual(parsed,m)
        legacy=copy.deepcopy(doc);legacy['schema']='articulated-model-v1';legacy['model']['mechanical'].pop('joint_cones');legacy['provenance'].pop('joint_cones');parsed,_=inputs.parse(inputs.common.canonical(legacy).encode());self.assertEqual(parsed.mechanical.joint_cones,())
        doc['model']['mechanical'].pop('joint_cones')
        with self.assertRaises(ValueError):inputs.parse(inputs.common.canonical(doc).encode())


if __name__=='__main__':unittest.main()
