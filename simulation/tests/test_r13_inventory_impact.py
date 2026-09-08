import unittest
import numpy as np
from simulation.src.odm_sim import r13_inventory_impact as m
from simulation.src.odm_sim import r13_storage_chain as chain
from simulation.tests.test_r13_storage_chain import fixture


class InventoryImpactTests(unittest.TestCase):
    def test_analytic_free_coordinate_and_release_direction(self):
        for side,speed in (('empty',-2.),('full',2.)):
            for restitution in (0.,.4,1.):
                row=m.impact(np.diag((3.,2.)),np.zeros((0,2)),(speed,1.),m.Boundary(0,side,restitution))
                self.assertAlmostEqual(row['velocity'][0],-restitution*speed)
                self.assertAlmostEqual(row['unresolved_impact_loss'],6*(1-restitution**2))
                self.assertLess(abs(row['energy_discrepancy']),1e-12)
            release=m.impact(np.eye(2),np.zeros((0,2)),(-speed,1.),m.Boundary(0,side))
            self.assertFalse(release['active']); self.assertEqual(release['unresolved_impact_loss'],0.)

    def test_empty_spool_closed_chain_momentum_and_power(self):
        model,s=fixture(); q=np.array(s.q); q[15]=0.; q[:3]=chain.storage_point(model,q)[0]
        v=np.zeros(len(q)); v[15]=-.1; v[:3]=chain.storage_point(model,q)[1]@v
        matrix,_=chain.integrals(model,q); _,c=chain.constraint(model,q)
        row=m.impact(matrix,c,v,m.Boundary(15,'empty'))
        self.assertLess(abs(row['velocity'][15]),1e-12)
        np.testing.assert_allclose(c@row['velocity'],c@v,atol=1e-13)
        delta=matrix@(row['velocity']-v)
        np.testing.assert_allclose(delta[:3]+delta[3:6]+delta[6:9],0.,atol=1e-13)
        _,j=chain.spatial.rotation(q[9:12])
        angular=np.cross(q[:3],delta[:3])+np.cross(q[3:6],delta[3:6])+np.cross(q[6:9],delta[6:9])+np.linalg.solve(j.T,delta[9:12])
        np.testing.assert_allclose(angular,0.,atol=1e-13)
        self.assertLess(abs(row['energy_discrepancy']),1e-12)
        self.assertGreater(row['unresolved_impact_loss'],0.)

    def test_seeded_coupled_inertia_constraints_and_defect_work(self):
        rng=np.random.default_rng(131930)
        for _ in range(200):
            a=rng.normal(size=(8,8)); mass=a.T@a+np.eye(8); c=rng.normal(size=(2,8)); v=rng.normal(size=8); v[0]=-abs(v[0])
            row=m.impact(mass,c,v,m.Boundary(0,'empty',.3))
            np.testing.assert_allclose(c@row['velocity'],c@v,atol=1e-12)
            self.assertLess(abs(row['energy_discrepancy']),1e-10)
            self.assertLess(row['force_balance_residual'],1e-10)


if __name__=='__main__': unittest.main()
