import unittest
from dataclasses import replace
import numpy as np
from scripts import cable_body_port as p

class CableBodyPortTests(unittest.TestCase):
    def fixture(self,mount=(0.,.2,0.)):
        return p.Model(p.body.Model((p.body.Segment(-1,40.,(2.,2.,2.)),),gravity=(0.,0.,0.)),p.cable.Model(cells=8,masses=(1.,.45)),mount=mount)

    def test_zero_offset_recovers_point_mass(self):
        m=self.fixture((0.,0.,0.));y=p.initial(m);dy,row=p.evaluate(m,y)
        original=replace(m.cable,masses=(40.,.45));z=p.cable.initial(original,gradient=(1.02,0.,0.));old,r=p.cable.evaluate(original,z)
        np.testing.assert_allclose(dy[:3],old[:3],atol=1e-12);np.testing.assert_allclose(dy[6:9],old[6:9],atol=1e-12)
        np.testing.assert_allclose(dy[12:15],old[3:6],atol=1e-12);np.testing.assert_allclose(dy[15:],old[9:],atol=1e-12)
        np.testing.assert_allclose(dy[9:12],0,atol=1e-12);self.assertAlmostEqual(row['energy'],r['energy'],places=12)

    def test_offset_generates_expected_torque(self):
        m=self.fixture();dy,r=p.evaluate(m,p.initial(m));np.testing.assert_allclose(r['traction'],[2.,0.,0.],atol=1e-12)
        np.testing.assert_allclose(r['generalized_body_force'],[2.,0.,0.,0.,0.,-.4],atol=1e-12)
        self.assertAlmostEqual(dy[11],-.2,places=12)

    def test_articulated_energy_momentum_and_closure_derivative(self):
        segments=(p.body.Segment(-1,40.,(2.,2.,2.)),p.body.Segment(0,120.,(5.,6.,7.),parent_joint=(0.,.3,0.),child_joint=(0.,-.2,0.),stiffness=2.,damping=.3))
        m=p.Model(p.body.Model(segments,gravity=(0.,0.,0.)),p.cable.Model(cells=8,masses=(1.,.45)),segment=1,mount=(.2,.1,.05));rng=np.random.default_rng(954);q=rng.normal(size=m.body.size)*.02;v=rng.normal(size=m.body.size)*.01;y=p.initial(m,q,v);dy,r=p.evaluate(m,y);eps=1e-6
        plus=p.evaluate(m,y+eps*dy)[1];minus=p.evaluate(m,y-eps*dy)[1]
        rate=(plus['energy']-minus['energy'])/(2*eps)
        self.assertAlmostEqual(rate+r['numerical_dissipation_rate']+r['body_heat_rate'],0.,delta=1e-7)
        np.testing.assert_allclose((plus['momentum']-minus['momentum'])/(2*eps),0,atol=1e-7)
        np.testing.assert_allclose((plus['closure']-minus['closure'])/(2*eps),0,atol=1e-8)
        self.assertLess(abs(r['port_power_error']),1e-12)

    def test_invalid_port_models(self):
        m=self.fixture()
        for kwargs in (dict(segment=1),dict(mount=(0.,0.)),dict(cable=replace(m.cable,masses=(40.,.45))),dict(body=replace(m.body,gravity=(0.,-9.81,0.)))):
            with self.assertRaises(ValueError):replace(m,**kwargs)
        with self.assertRaises(ValueError):p.evaluate(m,np.zeros(4))

if __name__=='__main__':unittest.main()
