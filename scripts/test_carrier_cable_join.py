import unittest
from dataclasses import replace
import numpy as np
from scripts import carrier_cable_join as c

class CarrierCableJoinTests(unittest.TestCase):
    def test_translation_recovery(self):
        m=c.Model(c.carrier.Model(ea=100.,density=.2,outlet=(0.,0.,0.),drum_center=(0.,0.,0.),gravity=(0.,-9.81,0.)))
        for speed in (-.2,0.,.2):
            y=c.initial(m,speed=speed);dy,r=c.evaluate(m,y,active=[0,1,2,6]);old=np.r_[y[:3],y[9:12],y[6],y[15],y[18:]];a,b=c.base.evaluate(c.mechanical(m),old)
            np.testing.assert_allclose(dy[9:12],a[3:6],atol=1e-10);self.assertAlmostEqual(dy[15],a[7],delta=1e-9);np.testing.assert_allclose(dy[21:],a[11:],atol=1e-10)
            self.assertAlmostEqual(r['energy'],b['energy'],delta=1e-9);self.assertAlmostEqual(r['numerical_energy_defect_rate'],b['numerical_energy_defect_rate'],delta=1e-8)

    def test_rotating_full_energy_momentum_and_closure(self):
        rng=np.random.default_rng(496)
        for flux in ('scalar','directional'):
            m=c.Model(c.carrier.Model(ea=100.,density=.2,drum_center=(.1,-.1,.03),outlet=(.2,.1,-.02),gravity=(.1,-9.81,.2)),flux=flux)
            for speed in (-.2,.2):
                y=c.initial(m,speed=speed);y[3:6]=[.1,-.2,.05];y[9:15]=rng.normal(size=6)*.01;y[24:]+=rng.normal(size=len(y)-24)*.001
                force=np.array([.3,.1,-.2]);extra=np.zeros(9);extra[7:]=[.01,-.02];dy,r=c.evaluate(m,y,drive=extra,hook_force=force);eps=1e-6
                a=c.evaluate(m,y+eps*dy,drive=extra,hook_force=force)[1];b=c.evaluate(m,y-eps*dy,drive=extra,hook_force=force)[1]
                self.assertAlmostEqual((a['energy']-b['energy'])/(2*eps)+r['numerical_energy_defect_rate'],r['external_power'],delta=2e-6)
                np.testing.assert_allclose((a['momentum']-b['momentum'])/(2*eps),r['total_mass']*np.asarray(m.carrier.gravity)+force,atol=1e-7,rtol=1e-8)
                np.testing.assert_allclose((a['closure']-b['closure'])/(2*eps),0,atol=1e-8)
                self.assertGreaterEqual(r['kinetic_flux_defect'],-1e-8)

    def test_invalid_complete_inputs(self):
        m=c.Model(c.carrier.Model())
        for kwargs in (dict(flux='unknown'),dict(cells=True),dict(flange_radius=.01)):
            with self.assertRaises(ValueError):replace(m,**kwargs)
        with self.assertRaises(ValueError):c.evaluate(m,np.zeros(3))

if __name__=='__main__':unittest.main()
