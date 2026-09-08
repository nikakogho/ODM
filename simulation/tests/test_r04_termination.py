from dataclasses import replace
import unittest
from simulation.src.odm_sim import r04_termination as m


class TerminationTests(unittest.TestCase):
    def test_static_series_and_mass(self):
        model=m.Model(); s=model.equilibrium(); row=m.inspect(model,s)
        self.assertAlmostEqual(row['reaction'],4)
        self.assertAlmostEqual(row['mass'],.25)
        self.assertAlmostEqual(row['energy'],.5*4*.06)
        t=m.step(model,s,.001)
        self.assertLess(max(abs(a-b) for a,b in zip(s.positions,t.positions)),1e-12)

    def test_dynamic_damping_and_no_duplicate_energy(self):
        for damping in (0.,.1,10.):
            model=m.Model(damping=damping,cable_viscosity=damping/10)
            s=model.equilibrium(); s=replace(s,velocities=(0.,)*7+(.05,))
            initial=m.inspect(model,s)['energy']
            for _ in range(100): s=m.step(model,s,.0001)
            self.assertLess(abs(initial-m.inspect(model,s)['energy']-s.heat),1e-11)
            self.assertGreaterEqual(s.heat,0)

    def test_command_release_energy_accounting(self):
        model=m.Model(); s=model.equilibrium(); initial=m.inspect(model,s)['energy']
        t=m.step(model,s,1e-5,release=True)
        self.assertFalse(t.retained); self.assertEqual(t.release_time,0)
        self.assertAlmostEqual(t.release_energy,m.inspect(model,s)['termination_energy'])
        self.assertAlmostEqual(initial,m.inspect(model,t)['energy']+t.heat+t.release_energy,places=11)
        self.assertEqual(m.inspect(model,t)['reaction'],0)

    def test_overload_event_inside_step(self):
        model=m.Model(retention_force=4.15,damping=0,cable_viscosity=0)
        s=replace(model.equilibrium(),velocities=(0.,)*7+(-1.,))
        t=m.step(model,s,.001)
        self.assertFalse(t.retained)
        self.assertGreater(t.release_time,0); self.assertLess(t.release_time,.001)
        self.assertAlmostEqual(m.inspect(model,s)['energy'],m.inspect(model,t)['energy']+t.release_energy+t.heat,places=10)

    def test_timestep_refinement(self):
        model=m.Model(cable_viscosity=0,damping=0); initial=model.equilibrium()
        initial=replace(initial,velocities=(0.,)*7+(.1,))
        solutions=[]
        for n in (10,20,40,320):
            s=initial
            for _ in range(n): s=m.step(model,s,.01/n)
            solutions.append(s.positions[-1])
        errors=[abs(x-solutions[-1]) for x in solutions[:-1]]
        self.assertTrue(all(b<a*.3 for a,b in zip(errors,errors[1:])))

    def test_invalid_and_slack(self):
        with self.assertRaises(m.EnergyError): m.Model(connector_mass=0)
        model=m.Model()
        with self.assertRaises(m.EnergyError): m.step(model,m.State((0.,)*8,(0.,)*8),.1)
        with self.assertRaises(m.EnergyError): m.step(model,model.equilibrium(),-1)


if __name__=='__main__': unittest.main()
