from dataclasses import replace
import unittest
from simulation.src.odm_sim import r12_subcycling as m


class SubcyclingTests(unittest.TestCase):
    def fixture(self):
        model=m.cable.Model(cells=8,ea=2.5e6,rho=.015,gravity=(0.,0.))
        s=m.cable.State(0.,25.,tuple((25.01*i/8,0.) for i in range(9)),((0.,0.),)*9)
        force=model.ea*(25.01/25-1)
        return model,s,((-force,0.),(force,0.))

    def test_actual_stiffness_resolved_and_restartable(self):
        model,s,f=self.fixture(); a,stats=m.advance(model,s,.001,end_forces=f)
        b,_=m.advance(model,s,.0005,end_forces=f); b,_=m.advance(model,b,.0005,end_forces=f)
        self.assertEqual(a.time,.001); self.assertGreater(stats['substeps'],10)
        self.assertLess(max(abs(x-y) for va,vb in zip(a.velocities,b.velocities) for x,y in zip(va,vb)),1e-8)
        initial=m.cable.evaluate(model,s,end_forces=f)['energy']
        final=m.cable.evaluate(model,a,end_forces=f)['energy']
        self.assertLess(abs(final+a.heat-a.work-initial),1e-8)

    def test_budget_failure_does_not_mutate_input(self):
        model,s,f=self.fixture()
        with self.assertRaisesRegex(m.EnergyError,'budget'): m.advance(model,s,1.,end_forces=f,max_substeps=1)
        self.assertEqual(s.time,0.)

    def test_physical_domain_failure_not_hidden(self):
        model,s,f=self.fixture(); s=replace(s,b=s.a)
        with self.assertRaisesRegex(m.EnergyError,'exhausted'): m.advance(model,s,.01,end_forces=f)


if __name__=='__main__': unittest.main()
