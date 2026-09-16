import unittest
from dataclasses import replace
import numpy as np
from scripts import carrier_current_join as c, flux_split_drive as old


def fixture():
    gear=c.geared.Model(ratio=25.)
    body=c.cable.carrier.Model(ea=100.,density=.2,motor_axial_inertia=gear.circuit.inertia,gear_axial_inertia=gear.output_inertia)
    return c.Model(c.cable.Model(body),gear)


class CurrentJoinTests(unittest.TestCase):
    def test_translation_recovers_original_ports(self):
        m=fixture();m=replace(m,mechanical=replace(m.mechanical,carrier=replace(m.mechanical.carrier,outlet=(0.,0.,0.))))
        prior=old.Model(mechanical=c.cable.mechanical(m.mechanical),gear=m.gear);active=[0,1,2,6,7,8]
        for speed,caps in [(0.,(100.,100.)),(.1,(.001,.002)),(-.1,(.001,.002)),(0.,(0.,0.))]:
            y=c.initial(m,speed=speed);y[16:18]=[2.,.3];y[7:9]=[.01,.002];size=24+6*m.mechanical.cells;y[size:size+3]=[1.,50.,50.01]
            z=old.initial(prior,speed=speed);n=14+6*m.mechanical.cells
            z[:n]=np.r_[y[:3],y[9:12],y[6],y[15],y[18:size]]
            z[n:n+6]=[1.,y[16],y[17],y[7]/m.gear.ratio-y[8],50.,50.01]
            dy,r=c.evaluate(m,y,.1,caps,active=active);dz,s=old.evaluate(prior,z,.1,caps)
            self.assertEqual(r['modes'],s['modes']);np.testing.assert_allclose(r['port_forces'],s['port_forces'],atol=1e-9)
            np.testing.assert_allclose(dy[9:12],dz[3:6],atol=1e-9);self.assertAlmostEqual(dy[15],dz[7],delta=1e-8)
            np.testing.assert_allclose(dy[16:18],dz[n+np.array([1,2])],atol=1e-8)
            np.testing.assert_allclose(dy[size:size+3],dz[n+np.array([0,4,5])],atol=1e-9)
            self.assertAlmostEqual(r['energy'],s['energy'],delta=1e-7)

    def test_rotating_random_power_and_heat(self):
        rng=np.random.default_rng(318);m=fixture();size=24+6*m.mechanical.cells
        for k in range(30):
            y=c.initial(m,speed=float(rng.uniform(-.2,.2)));y[3:6]=rng.normal(size=3)*.1;y[9:15]=rng.normal(size=6)*.1;y[16:18]=rng.normal(size=2);y[7:9]=rng.normal(size=2)*.01;y[size:size+3]=[rng.uniform(-5,5),50.,50.01]
            dy,r=c.evaluate(m,y,.1,(.02,.03),connected=bool(k%2),isolated=bool(k%3),dump=bool(k%5))
            self.assertLess(abs(r['power_residual']),1e-8);self.assertTrue(np.all(dy[size+3:]>=0.))

    def test_real_housing_reaction(self):
        m=fixture();y=c.initial(m,speed=0.,gradient=(1.,0.,0.));size=24+6*m.mechanical.cells;y[size]=2.
        dy,r=c.evaluate(m,y)
        self.assertGreater(abs(dy[14]),1e-7);self.assertGreater(dy[16],0.)
        eps=1e-7
        a=c.cable.evaluate(m.mechanical,y[:size]+eps*dy[:size])[1]
        b=c.cable.evaluate(m.mechanical,y[:size]-eps*dy[:size])[1]
        np.testing.assert_allclose((a['angular_momentum']-b['angular_momentum'])/(2*eps),0.,atol=1e-9)

    def test_reject_mismatched_inertia_and_invalid_inputs(self):
        m=fixture()
        with self.assertRaises(ValueError):replace(m,gear=replace(m.gear,output_inertia=.123))
        y=c.initial(m)
        for kwargs in (dict(caps=(-1.,0.)),dict(duty=2.),dict(connected=1)):
            with self.assertRaises(ValueError):c.evaluate(m,y,**kwargs)


if __name__=='__main__':unittest.main()
