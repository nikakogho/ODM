import unittest
import numpy as np
from scripts import vertical_gravity_flux_candidate as candidate


def fixture(n=16,gravity=9.81):
    c=candidate.original;m=c.Model(material=c.f.Material(ea=2.5e6,density=.015),cells=n,gravity=(0.,-float(gravity),0.));h=1./n
    g=np.zeros((n,3));g[:,1]=1.+(1000.+m.material.density*gravity*(np.arange(n)+.5)*h)/m.material.ea
    y=c.initial(m,length=1.,speed=0.,gradient=(0.,1.001,0.));y[14:14+3*n]=g.ravel();y[8:11]=h*g.sum(axis=0)
    return m,y


class Tests(unittest.TestCase):
    def test_hydrostatic_cell_and_endpoint_oracle(self):
        for n in (4,8,16,32,64):
            m,y=fixture(n);dy,row=candidate.evaluate(m,y)
            with self.subTest(n=n):
                self.assertLess(max(abs(dy[14:14+3*n])),1e-8)
                self.assertLess(max(abs(dy[14+3*n:])),2e-5)
                np.testing.assert_allclose(row['endpoint_tractions'][:,1],[1000.,1000.+m.material.density*9.81],atol=1e-8,rtol=0.)
    def test_zero_gravity_is_exact_original(self):
        m,y=fixture(gravity=0.);y[7]=.01;y[14+3*m.cells+1::3]=.01
        a,ra=candidate.original.evaluate(m,y);b,rb=candidate.evaluate(m,y)
        np.testing.assert_array_equal(a,b);self.assertEqual(ra['numerical_energy_defect_rate'],rb['numerical_energy_defect_rate'])
    def test_total_momentum_and_closure_rates_unchanged(self):
        for n in (4,16,32):
            m,y=fixture(n);h=y[6]/n;rho=m.material.density
            a,_=candidate.original.evaluate(m,y);b,_=candidate.evaluate(m,y);delta=b-a
            carrier=m.dry_mass+rho*(m.total_length-y[6])
            momentum=carrier*delta[3:6]+m.hook_mass*delta[11:14]+rho*h*delta[14+3*n:].reshape(n,3).sum(axis=0)
            np.testing.assert_allclose(momentum,0.,atol=1e-12,rtol=0.)
            np.testing.assert_allclose(delta[14:14+3*n].reshape(n,3).sum(axis=0),0.,atol=1e-12,rtol=0.)
    def test_reported_energy_rate_against_centered_energy_difference(self):
        # Independent finite-difference derivative of the original stored-energy
        # expression: not the candidate's flux-difference bookkeeping formula.
        m,y=fixture(8);n=m.cells;y[4]=.002;y[12]=-.001;y[7]=.0001;y[14+3*n+1::3]=np.linspace(-.001,.002,n)
        dy,row=candidate.evaluate(m,y,drive_force=10.)
        # The original operator deliberately accepts real states only.
        errors=[]
        for dt in (1e-5,5e-6,2.5e-6):
            ep=candidate.original.evaluate(m,y+dt*dy,drive_force=10.)[1]['energy']
            em=candidate.original.evaluate(m,y-dt*dy,drive_force=10.)[1]['energy']
            errors.append(abs((ep-em)/(2*dt)+row['numerical_energy_defect_rate']-row['external_power']))
        self.assertLess(min(errors),1e-4)
    def test_unsupported_geometry_and_clamp_refused(self):
        m,y=fixture();y[14]=.001
        with self.assertRaises(ValueError):candidate.evaluate(m,y)
        m,y=fixture();y[15]=1.
        with self.assertRaises(ValueError):candidate.evaluate(m,y)
        m,y=fixture();y[14+3*m.cells+1]=-100.
        with self.assertRaises(ValueError):candidate.evaluate(m,y)


if __name__=='__main__':unittest.main()
