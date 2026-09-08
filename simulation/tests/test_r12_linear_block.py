from dataclasses import replace
import unittest
import numpy as np
from simulation.src.odm_sim import r12_linear_block as m


class LinearBlockTests(unittest.TestCase):
    def state(self,model):
        s=model.equilibrium()
        return replace(s,velocities=tuple(float(.001*np.sin(np.pi*(i+1)/model.cells)) for i in range(model.cells)))

    def test_exact_semigroup_and_energy(self):
        model=m.physical.Model(); block=m.Block(model); s=self.state(model)
        initial=m.physical.inspect(model,s)['energy']
        a=block.advance(s,.01); b=block.advance(block.advance(s,.004),.006)
        self.assertLess(max(abs(x-y) for x,y in zip(a.positions+a.velocities,b.positions+b.velocities)),1e-11)
        self.assertAlmostEqual(a.heat,b.heat,places=12)
        self.assertLess(abs(m.physical.inspect(model,a)['energy']+a.heat-initial),1e-12)

    def test_independent_midpoint_refines_to_exact(self):
        model=m.physical.Model(); block=m.Block(model); s=self.state(model); exact=block.advance(s,.01); errors=[]
        for count in (10,20,40):
            current=s
            for _ in range(count): current=m.physical.step(model,current,.01/count)
            errors.append(max(abs(a-b) for a,b in zip(current.velocities,exact.velocities)))
        self.assertTrue(all(b<a*.3 for a,b in zip(errors,errors[1:])))

    def test_modal_heat_matches_quadrature(self):
        model=m.physical.Model(); block=m.Block(model); s=self.state(model); z=block.coordinates(s); dt=.01
        nodes,weights=np.polynomial.legendre.leggauss(32); loss=0.
        for node,weight in zip(nodes,weights):
            evolution,_=block.transition(float(dt*(node+1)/2)); value=evolution@z
            loss+=float(value@block.loss_operator@value)*weight*dt/2
        evolved=block.advance(s,dt)
        self.assertAlmostEqual(evolved.heat,loss,places=12)

    def test_event_bound_rejects_large_motion_without_changing_state(self):
        model=m.physical.Model(); block=m.Block(model); s=replace(model.equilibrium(),velocities=(-100.,)*8)
        self.assertFalse(block.admissibility(s)['admissible'])
        with self.assertRaises(m.EnergyError): block.advance(s,1)
        self.assertEqual(s.time,0)

    def test_real_stiffness_and_cache(self):
        model=m.physical.Model(cells=16,length=25,ea=2.5e6,density=.015,stiffness=2e6,anchor=25.01,retention_force=10000)
        block=m.block(model); s=self.state(model); initial=m.physical.inspect(model,s)['energy']
        self.assertIs(m.block(model),block)
        t=block.advance(s,.1)
        self.assertLess(abs(m.physical.inspect(model,t)['energy']+t.heat-initial),1e-8)


if __name__=='__main__': unittest.main()
