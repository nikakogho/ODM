from dataclasses import replace
import unittest
import numpy as np
from simulation.src.odm_sim import r13_storage_chain as m
from simulation.src.odm_sim import r13_world_orientation as world
from simulation.src.odm_sim import r13_world_hybrid as hybrid
from simulation.tests.test_r13_storage_chain import fixture


class DistributedChainTests(unittest.TestCase):
    def test_refinement_preserves_initial_energy_mass_momentum(self):
        model,initial=fixture(); rng=np.random.default_rng(131911)
        initial=m.consistent_state(model,initial.q,rng.normal(size=17)*.001)
        baseline=m.evaluate(model,initial)
        for cells in (2,4):
            refined,s=m.refine_spans(model,initial,cells); row=m.evaluate(refined,s)
            self.assertEqual(len(s.q),17+12*(cells-1)); self.assertEqual(row['material_mass'],baseline['material_mass'])
            self.assertLess(abs(row['energy']-baseline['energy']),1e-8)
            np.testing.assert_allclose(row['momenta'],baseline['momenta'],atol=1e-12)
            self.assertGreater(np.linalg.eigvalsh(row['mass'])[0],0.)
            self.assertLess(abs(row['energy_rate']-row['constraint_power']),1e-9)

    def test_new_nodes_evolve_and_account_energy(self):
        model,start=fixture(); model,start=m.refine_spans(model,start,2)
        before=m.evaluate(model,start); state=m.step(model,start,1e-6); after=m.evaluate(model,state)
        self.assertNotEqual(start.q[17:],state.q[17:])
        self.assertLess(abs(after['energy']-before['energy']-state.work-state.constraint_work),1e-9)
        np.testing.assert_allclose(before['momenta'],after['momenta'],atol=1e-10)

    def test_world_frame_transforms_all_internal_positions_and_tangents(self):
        model,start=fixture(); model,start=m.refine_spans(model,start,2); s=world.from_chart(start)
        quat=world.quaternion_from_vector(np.array((.3,.5,-.2))); r=np.array(world.body.quat_matrix(quat)); origin=np.array((1.,2.,3.))
        q=np.array(start.q); v=np.array(start.v)
        moved=hybrid.to_world(model,start,r,origin,quat); lm,ls,_,_=world.local_view(model,moved)
        np.testing.assert_allclose(ls.q,start.q,atol=1e-14)
        a=world.evaluate(model,s); b=world.evaluate(model,moved)
        np.testing.assert_allclose(b['acceleration'],world.velocity_transform(model,r).T@a['acceleration'],atol=1e-8,rtol=1e-8)
        self.assertAlmostEqual(a['energy'],b['energy'],places=11)


if __name__=='__main__': unittest.main()
