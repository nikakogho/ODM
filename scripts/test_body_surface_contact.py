import unittest
from dataclasses import replace
import numpy as np
from scripts import body_surface_contact as c,articulated_body as b,body_winding_join as j,body_drive_join as d,test_body_drive_join as fixture


class SurfaceTests(unittest.TestCase):
    def fixture(self):
        m=b.Model((b.Segment(-1,40.,(4.,5.,4.)),b.Segment(0,80.,(8.,9.,8.),(0.,-.3,0.),(0.,.3,0.))),gravity=(0.,0.,0.));q=np.array((0.,.7,0.,.1,.2,-.1,-.2,.1,.3));v=np.zeros(m.size)
        p=c.Contact(1,(.2,.3,.15),(0.,1.,0.),0.,1000.,10.,.01);return m,q,v,p

    def test_contact_force_matches_all_coordinate_energy_gradient(self):
        m,q,v,p=self.fixture();p=replace(p,damping=0.);row=c.evaluate(m,q,v,p);self.assertLess(row['gap'],0.);gradient=np.zeros(m.size)
        for i in range(m.size):
            delta=np.zeros(m.size);delta[i]=1e-6;gradient[i]=-(c.evaluate(m,q+delta,v,p)['potential']-c.evaluate(m,q-delta,v,p)['potential'])/2e-6
        np.testing.assert_allclose(row['force'],gradient,atol=1e-7,rtol=1e-8)

    def test_passivity_and_declared_area_reporting(self):
        m,q,v,p=self.fixture()
        for speed in (-1.,0.,100.):
            v[:3]=(0.,speed,0.);row=c.evaluate(m,q,v,p);elastic=c.evaluate(m,q,v,replace(p,damping=0.));self.assertGreaterEqual(row['heat'],0.);self.assertGreaterEqual(row['load'],0.)
            self.assertAlmostEqual(float((row['force']-elastic['force'])@v)+row['heat'],0.,places=10);self.assertAlmostEqual(row['reporting_pressure']*p.reporting_area,row['load'])

    def test_separated_surface_has_no_force_or_adhesion(self):
        m,q,v,p=self.fixture();q[1]=2.;row=c.evaluate(m,q,v,p);np.testing.assert_array_equal(row['force'],0.);self.assertEqual((row['heat'],row['potential'],row['load']),(0.,0.,0.))

    def test_stationary_plane_energy_with_coupled_actual_current(self):
        m=fixture.DriveBodyTests().model();contact=c.Contact(0,(.2,.3,.15),(0.,1.,0.),-.75,1000.,10.,.01);m=replace(m,mechanical=replace(m.mechanical,contacts=(contact,)));initial=d.initial(m,mode='clutch');energy=d.accounted(m,initial);outputs=[]
        for count,dt in ((10,1e-5),(20,5e-6)):
            s=initial
            for _ in range(count):s=d.step(m,s,dt,request=-10.)
            self.assertLess(abs(d.accounted(m,s)-energy),1e-7);outputs.append(s)
        np.testing.assert_allclose(outputs[0].v,outputs[1].v,atol=1e-7,rtol=0.)

    def test_external_wall_reaction_matches_total_momentum_rate(self):
        m=fixture.DriveBodyTests().model().mechanical;p=c.Contact(0,(.2,.3,.15),(0.,1.,0.),-.75,1000.,0.,.01);m=replace(m,contacts=(p,));q,v=j.initial(m);row=j.evaluate(m,q,v);rate=j.evaluate(m,q,row['acceleration']);load=row['contacts'][0]
        np.testing.assert_allclose(rate['momentum'],-load['wall_reaction'],atol=1e-9);np.testing.assert_allclose(rate['angular_momentum'],np.cross(load['point'],-load['wall_reaction']),atol=1e-9)

    def test_invalid_shape_or_conflicting_surface_rejected(self):
        m,q,v,p=self.fixture()
        with self.assertRaises(ValueError):replace(p,normal=(0.,2.,0.))
        with self.assertRaises(ValueError):replace(p,reporting_area=0.)
        joined=fixture.DriveBodyTests().model().mechanical
        with self.assertRaises(ValueError):replace(joined,contacts=(p,replace(p,radii=(1.,1.,1.))))


if __name__=='__main__':unittest.main()
