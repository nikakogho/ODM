import unittest
import numpy as np
from scipy.integrate import solve_ivp
from scripts import flux_endpoint_masses as j


class EndpointFluxTests(unittest.TestCase):
    def test_semidiscrete_energy_momentum_and_geometric_balance(self):
        rng=np.random.default_rng(2009)
        for _ in range(20):
            m=j.Model(cells=5);y=j.initial(m);y[6:]+=rng.normal(size=len(y)-6)*.002;forces=rng.normal(size=(2,3));dy,row=j.evaluate(m,y,forces)
            eps=1e-6;before=j.evaluate(m,y-eps*dy,forces)[1];after=j.evaluate(m,y+eps*dy,forces)[1]
            self.assertAlmostEqual((after['energy']-before['energy'])/(2*eps),row['external_power']-row['numerical_dissipation_rate'],places=7)
            np.testing.assert_allclose((after['momentum']-before['momentum'])/(2*eps),sum(forces),atol=1e-9)
            np.testing.assert_allclose(dy[3:6]-dy[:3]-m.length/m.cells*sum(dy[12:12+3*m.cells].reshape(m.cells,3)),0.,atol=2e-12)
            self.assertGreaterEqual(row['numerical_dissipation_rate'],0.)

    def test_uniform_slack_translation_has_no_force(self):
        m=j.Model();y=j.initial(m,(.8,0,0),(.3,.2,-.1));dy,row=j.evaluate(m,y)
        np.testing.assert_allclose(dy[6:],0.,atol=1e-14);self.assertEqual(row['numerical_dissipation_rate'],0.)

    def test_boundary_does_not_push_when_endpoint_closes_rapidly(self):
        m=j.Model();y=j.initial(m);y[6]=10.;y[9]=-10.;_,row=j.evaluate(m,y)
        np.testing.assert_allclose(row['endpoint_tractions'],0.,atol=1e-14);self.assertGreaterEqual(row['numerical_dissipation_rate'],0.)

    def test_endpoint_recoil_and_time_tolerance_agreement(self):
        m=j.Model();y=j.initial(m);outputs=[]
        for tolerance in (1e-8,1e-10):
            sol=solve_ivp(lambda t,y:j.evaluate(m,y)[0],(0,.02),y,rtol=tolerance,atol=tolerance*.01,method='DOP853');self.assertTrue(sol.success);outputs.append(sol.y[:,-1])
        np.testing.assert_allclose(outputs[0],outputs[1],atol=1e-8,rtol=0.)
        final=j.evaluate(m,outputs[1])[1];np.testing.assert_allclose(final['momentum'],0.,atol=1e-12);np.testing.assert_allclose(final['closure'],0.,atol=1e-12)
        self.assertGreater(outputs[1][6],0.);self.assertLess(outputs[1][9],0.);self.assertLess(final['energy'],j.evaluate(m,y)[1]['energy'])

    def test_galilean_covariance_of_accelerations(self):
        m=j.Model();a=j.initial(m);b=a.copy();boost=np.array([2.,-.4,.7]);b[6:12]+=np.tile(boost,2);b[12+3*m.cells:]+=np.tile(boost,m.cells)
        da=j.evaluate(m,a)[0];db=j.evaluate(m,b)[0]
        np.testing.assert_allclose(db[6:],da[6:],atol=1e-12);np.testing.assert_allclose(db[:6]-da[:6],np.tile(boost,2),atol=1e-12)


if __name__=='__main__':unittest.main()
