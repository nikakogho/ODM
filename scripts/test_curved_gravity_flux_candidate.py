import unittest
import numpy as np
from dataclasses import replace
from scripts import curved_gravity_flux_candidate as candidate
from scripts.curved_cable_equilibrium_oracle import sample


def fixture(n=16,soft=False):
    ea,rho,L,p=(10000.,.2,3.,[1,-2,1]) if soft else (2.5e6,.015,1.,[600,800,0])
    data=sample(ea,rho,L,n,p,[0,-9.81,0],32)
    c=candidate.original;m=c.Model(material=c.f.Material(ea=ea,density=rho),cells=n,gravity=(0.,-9.81,0.))
    y=c.initial(m,length=L,speed=0.);y[8:11]=data['positions'][-1];y[14:14+3*n]=data['gradients'].ravel()
    return m,y,data


class Tests(unittest.TestCase):
    def test_static_curved_fields_and_end_tractions(self):
        for soft in (False,True):
            for n in (8,16,32,64):
                m,y,data=fixture(n,soft);dy,row=candidate.evaluate(m,y)
                with self.subTest(soft=soft,n=n):
                    self.assertLess(max(abs(dy[14:14+3*n])),2e-7)
                    self.assertLess(max(abs(dy[14+3*n:])),2e-4)
                    np.testing.assert_allclose(row['endpoint_tractions'],data['face_tractions'][[0,-1]],atol=2e-6,rtol=0)

    def test_moving_payout_momentum_closure_and_energy(self):
        m,y,_=fixture(8);n=m.cells;rho=m.material.density;h=y[6]/n
        y[3:6]=[.002,-.001,.001];y[11:14]=[-.001,.002,.001];y[7]=.0001
        y[14+3*n:]=np.random.default_rng(81).normal(0,.001,3*n)
        old,_=candidate.original.evaluate(m,y,10.)
        dy,row=candidate.evaluate(m,y,10.);delta=dy-old
        carrier=m.dry_mass+rho*(m.total_length-y[6])
        np.testing.assert_allclose(carrier*delta[3:6]+m.hook_mass*delta[11:14]+rho*h*delta[14+3*n:].reshape(n,3).sum(axis=0),0.,atol=1e-10,rtol=0)
        np.testing.assert_allclose(delta[14:14+3*n].reshape(n,3).sum(axis=0),0.,atol=1e-10,rtol=0)
        errors=[]
        for dt in (1e-6,5e-7,2.5e-7):
            ep=candidate.original.evaluate(m,y+dt*dy,10.)[1]['energy'];em=candidate.original.evaluate(m,y-dt*dy,10.)[1]['energy']
            errors.append(abs((ep-em)/(2*dt)+row['numerical_energy_defect_rate']-row['external_power']))
        self.assertLess(min(errors),2e-5)

    def test_rotational_covariance(self):
        m,y,_=fixture(8);q=np.array([[0.,0.,1.],[1.,0.,0.],[0.,1.,0.]])
        def rotate(z):
            z=z.copy()
            for part in (slice(0,3),slice(3,6),slice(8,11),slice(11,14)):z[part]=q@z[part]
            z[14:]=(z[14:].reshape(-1,3)@q.T).ravel()
            return z
        a,ra=candidate.evaluate(m,y);b,rb=candidate.evaluate(replace(m,gravity=tuple(map(float,q@np.array(m.gravity)))),rotate(y))
        np.testing.assert_allclose(b,rotate(a),atol=1e-6,rtol=0)

    def test_zero_gravity_taut_limit(self):
        m,y,_=fixture(8);m=replace(m,gravity=(0.,0.,0.));y[14:14+3*m.cells]=np.tile([.6006,.8008,0.],m.cells)
        old,_=candidate.original.evaluate(m,y);new,_=candidate.evaluate(m,y)
        np.testing.assert_allclose(new,old,atol=1e-6,rtol=0)

    def test_boundary_clamp_refused(self):
        m,y,_=fixture(8);y[11:14]=-100*np.array([.6,.8,0.])
        with self.assertRaisesRegex(ValueError,'clamp'):candidate.evaluate(m,y)

    def test_curved_apparent_slack_energy_accounting(self):
        m,y,_=fixture(8,True);n=m.cells
        y[14+3*n:]=np.random.default_rng(82).normal(0,.001,3*n)
        dy,row=candidate.evaluate(m,y)
        errors=[]
        for dt in (1e-5,5e-6,2.5e-6):
            ep=candidate.original.evaluate(m,y+dt*dy)[1]['energy']
            em=candidate.original.evaluate(m,y-dt*dy)[1]['energy']
            errors.append(abs((ep-em)/(2*dt)+row['numerical_energy_defect_rate']))
        self.assertLess(max(errors),1e-5)


if __name__=='__main__':unittest.main()
