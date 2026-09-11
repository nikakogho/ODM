import unittest
import numpy as np
from scripts import cable_observation as observer,variational_dissipation as dissipation


class ObservationTests(unittest.TestCase):
    def test_viscous_traction_matches_generalized_force_and_heat(self):
        m=observer.w.Model(cells=4,ea=6000.);q,v=observer.w.initial(m,length=.3,stretch=1.01);v[6]=.01;v[7:19]=np.linspace(0.,.04,12);rows=observer.tension(m,q,v,6.)
        points=observer.w.kinematics(m,q)[3];maps=observer.w.kinematics(m,q)[4];h=q[6]/m.cells;force=np.zeros(m.size);heat=0.
        for i,row in enumerate(rows):
            edge=points[i+1]-points[i];length=np.linalg.norm(edge);gradient=(edge/length)@(maps[i+1]-maps[i])/h;gradient[6]-=(length/h)/q[6];force-=h*row['viscous']*gradient;heat+=h*row['viscous']*row['strain_rate'];self.assertGreaterEqual(row['total'],0.)
        expected,_,dissipated=dissipation.evaluate(m,q,v,dissipation.Parameters(air_density=0.,strain_viscosity=6.));np.testing.assert_allclose(force,expected,atol=1e-13);self.assertAlmostEqual(heat,dissipated,places=13)

    def test_strain_rate_is_geometry_derivative_and_translation_invariant(self):
        m=observer.w.Model(cells=2);q,v=observer.w.initial(m,stretch=1.01);v[6]=.02;v[7]=.03;eps=1e-6
        def stretch(q):return np.linalg.norm(np.diff(observer.w.kinematics(m,q)[3],axis=0),axis=1)/(q[6]/m.cells)
        rows=observer.tension(m,q,v,6.);np.testing.assert_allclose([r['strain_rate'] for r in rows],(stretch(q+eps*v)-stretch(q-eps*v))/(2*eps),atol=1e-9)
        boost=v.copy();boost[:3]+=(.1,.2,.3)
        for i in range(m.cells):boost[7+3*i:10+3*i]+=(.1,.2,.3)
        np.testing.assert_allclose([r['total'] for r in rows],[r['total'] for r in observer.tension(m,q,boost,6.)],atol=1e-12)

    def test_zero_viscosity_slack_and_unloading_limits(self):
        m=observer.w.Model();q,v=observer.w.initial(m,stretch=1.001);rows=observer.tension(m,q,v,0.);self.assertTrue(all(r['total']==r['elastic'] for r in rows))
        q,v=observer.w.initial(m,stretch=.99);self.assertTrue(all(r['total']==0 for r in observer.tension(m,q,v,6.)))


if __name__=='__main__':unittest.main()
