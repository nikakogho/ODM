import unittest
import numpy as np
from scripts import ale_flux_reel as j


class AleFluxReelTests(unittest.TestCase):
    def test_slack_retrieval_trace_perturbation_is_not_energy_source(self):
        m=j.Model();y=j.initial(m,speed=-.2,gradient=(.8,0.,0.));y[14+3*m.cells+1]=.1
        _,row=j.evaluate(m,y);self.assertGreaterEqual(row['numerical_energy_defect_rate'],0.)
        np.testing.assert_allclose(row['endpoint_tractions'],0.,atol=1e-14);self.assertGreater(np.linalg.norm(row['outlet_numerical_force']),0.)

    def test_seeded_slack_taut_bidirectional_trace_defects(self):
        rng=np.random.default_rng(934);m=j.Model()
        for _ in range(100):
            y=j.initial(m,speed=float(rng.uniform(-1.,1.)),gradient=(float(rng.uniform(.5,1.5)),0.,0.));y[14:]+=rng.normal(size=len(y)-14)*.001
            self.assertGreaterEqual(j.evaluate(m,y)[1]['numerical_energy_defect_rate'],-1e-10)

    def test_mass_momentum_geometry_and_energy_rate_both_directions(self):
        m=j.Model()
        for speed in (-.2,.2):
            y=j.initial(m,speed=speed);dy,row=j.evaluate(m,y,3.);eps=1e-6;before=j.evaluate(m,y-eps*dy,3.)[1];after=j.evaluate(m,y+eps*dy,3.)[1]
            self.assertEqual(before['total_mass'],after['total_mass'])
            np.testing.assert_allclose((after['momentum']-before['momentum'])/(2*eps),0.,atol=1e-10)
            self.assertAlmostEqual((after['energy']-before['energy'])/(2*eps),row['external_power']-row['numerical_energy_defect_rate'],places=8)
            h=y[6]/m.cells
            np.testing.assert_allclose(dy[8:11]-dy[:3]-dy[6]/m.cells*sum(y[14:14+3*m.cells].reshape(m.cells,3))-h*sum(dy[14:14+3*m.cells].reshape(m.cells,3)),0.,atol=1e-12)

    def test_velocity_boost_does_not_change_relative_accelerations(self):
        m=j.Model();boost=np.array([1.2,-.3,.7]);a=j.initial(m);b=j.initial(m,velocity=tuple(boost));da,ra=j.evaluate(m,a);db,rb=j.evaluate(m,b)
        np.testing.assert_allclose(da[3:8],db[3:8],atol=1e-12);np.testing.assert_allclose(da[11:],db[11:],atol=1e-12)
        np.testing.assert_allclose(rb['momentum']-ra['momentum'],ra['total_mass']*boost,atol=1e-12)
        self.assertAlmostEqual(rb['energy']-ra['energy'],boost@ra['momentum']+.5*ra['total_mass']*(boost@boost),places=11)

    def test_inventory_and_initial_interface(self):
        m=j.Model();y=j.initial(m);_,row=j.evaluate(m,y);np.testing.assert_allclose(row['closure'],0.,atol=1e-14)
        for length in (0.,m.total_length):
            bad=y.copy();bad[6]=length
            with self.assertRaises(ValueError):j.evaluate(m,bad)


if __name__=='__main__':unittest.main()
