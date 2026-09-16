import unittest
import numpy as np
from scripts import impedance_endpoint_candidate as e


class EndpointTests(unittest.TestCase):
    def test_shared_flux_power_and_momentum(self):
        rng=np.random.default_rng(20);m=e.Model(cells=8)
        for _ in range(50):
            y=e.initial(m);y[6:12]=rng.normal(size=6)*.1;y[12:36]=rng.normal(size=24)*.02+np.tile([1,0,0],8);y[36:]=rng.normal(size=24)*.1
            forces=rng.normal(size=(2,3));dy,r=e.evaluate(m,y,forces)
            self.assertGreaterEqual(r['numerical_dissipation_rate'],-1e-12)
            self.assertAlmostEqual(r['energy_rate']+r['numerical_dissipation_rate'],r['external_power'],places=10)
            momentum_rate=np.asarray(m.masses)@dy[6:12].reshape(2,3)+m.material.density*m.length/m.cells*dy[36:].reshape(8,3).sum(axis=0)
            np.testing.assert_allclose(momentum_rate,forces.sum(axis=0),atol=1e-11)
            np.testing.assert_allclose(dy[3:6]-dy[:3],m.length/m.cells*dy[12:36].reshape(8,3).sum(axis=0),atol=1e-12)

    def test_axial_recovery(self):
        m=e.Model(cells=8);y=e.initial(m);y[12:36].reshape(8,3)[:,0]+=np.linspace(0,.02,8);y[36:].reshape(8,3)[:,0]=np.linspace(0,.1,8)
        np.testing.assert_allclose(e.evaluate(m,y)[0],e.base.evaluate(m,y)[0],atol=1e-10)

    def test_sparsity_contains_independent_derivative(self):
        m=e.Model(cells=4);y=e.initial(m);rng=np.random.default_rng(88);y+=rng.normal(size=y.size)*1e-4
        pattern=e.sparsity(4).toarray()[:-1,:-1]
        for j in range(len(y)):
            d=np.zeros_like(y);d[j]=1e-6
            column=(e.evaluate(m,y+d)[0]-e.evaluate(m,y-d)[0])/(2e-6)
            self.assertLess(np.max(abs(column[pattern[:,j]==0]),initial=0),1e-9)

    def test_invalid_forces(self):
        m=e.Model()
        for force in ((0,0),np.full((2,3),np.nan)):
            with self.assertRaises(ValueError):e.evaluate(m,e.initial(m),force)


if __name__=='__main__':unittest.main()
