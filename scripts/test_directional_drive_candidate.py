import unittest
from dataclasses import replace
import numpy as np
from scripts import directional_drive_candidate as d,impedance_ale_candidate as reference,supported_scenario_inputs as inputs

class DirectionalDriveTests(unittest.TestCase):
    def test_matches_uncompiled_directional_equations(self):
        rng=np.random.default_rng(371)
        for ea,rho in ((100.,.2),(2.5e6,.015)):
            m=reference.Model(cells=8,material=reference.flux.material_flux.Material(ea,rho),gravity=(0.,-9.81,0.))
            for _ in range(20):
                y=reference.initial(m,speed=float(rng.uniform(-.1,.1)),gradient=(1.001,.02,0.));y[14:]+=rng.normal(size=48)*.002
                a,ar=reference.evaluate(m,y);b,br=d.evaluate(m,y)
                np.testing.assert_allclose(a,b,rtol=1e-8,atol=1e-6)
                self.assertAlmostEqual(ar['energy'],br['energy'],delta=1e-7)
                self.assertAlmostEqual(ar['numerical_energy_defect_rate'],br['numerical_energy_defect_rate'],delta=max(1e-7,abs(ar['numerical_energy_defect_rate'])*1e-8))

    def test_axial_full_drive_recovery(self):
        m,s,_=inputs.initial(inputs.example());y=np.array(s.physical)
        for caps in ((0.,150.),(1000.,0.),(1000.,150.),(0.,0.)):
            a,ar=d.compiled.evaluate(m,y,caps=caps,event_probe=True);b,br=d.drive.evaluate(m,y,caps=caps,event_probe=True)
            np.testing.assert_allclose(a,b,rtol=1e-9,atol=1e-7)
            self.assertEqual(ar['modes'],br['modes'])

    def test_stable_parts_and_no_global_mutation(self):
        m,s,_=inputs.initial(inputs.example());y=np.array(s.physical[:38]);base=y[14:26].reshape(4,3).copy();increment=np.zeros_like(base);increment[:,1]=[1e-17,-1e-17,2e-17,-2e-17]
        y[14:26]=(base+increment).ravel()
        a,_=d.compiled.kernel.evaluate(m.mechanical,y,gradient_parts=(base,increment));b,_=d.evaluate(m.mechanical,y,gradient_parts=(base,increment))
        np.testing.assert_allclose(a,b,rtol=1e-8,atol=1e-7)
        self.assertIs(d.sparse.advance.__globals__['h'],d.compiled.h)
        self.assertIsNot(d._advance.__globals__['h'],d.compiled.h)

    def test_short_axial_interval(self):
        m,s,_=inputs.initial(inputs.example());a,_=d.sparse.advance(m,s,.0002);b,report=d.advance(m,s,.0002)
        np.testing.assert_allclose(a.physical,b.physical,rtol=1e-8,atol=1e-7)
        self.assertLess(abs(report['energy_error']),1e-6)
        self.assertIn('directional interior flux',report['scope'])

if __name__=='__main__':unittest.main()
