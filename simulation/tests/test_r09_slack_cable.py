import math
from dataclasses import replace
import unittest
from simulation.src.odm_sim import r09_slack_cable as m


class SlackTests(unittest.TestCase):
    def test_law_is_energy_derivative_and_never_compressive(self):
        material=m.Material(hardening=10)
        for l in (.5,.99,1.,1.01,1.1):
            tension,energy,_=material.law(l)
            self.assertGreaterEqual(tension,0); self.assertGreaterEqual(energy,0)
            if l!=1:
                derivative=(material.law(l+1e-6)[1]-material.law(l-1e-6)[1])/2e-6
                self.assertAlmostEqual(tension,derivative,places=6)
        self.assertEqual(material.law(.9),(0,0,0))

    def test_uniform_payout_and_retrieval_including_slack(self):
        material=m.Material()
        for stretch in (.8,1.,1.03):
            for feed in (-1,1):
                s=m.State(0,1,(stretch,)*16,(.2,)*16,0)
                t,row=m.step(material,s,dt=.0001,new_a=feed*.0001,new_b=1,left_boundary=(stretch,.2),right_boundary=(stretch,.2))
                self.assertLess(max(abs(l-stretch) for l in t.stretches),1e-12)
                self.assertAlmostEqual(t.inventory(material)['energy'],s.inventory(material)['energy']+row['energy_input'])
                self.assertAlmostEqual(t.inventory(material)['mass'],s.inventory(material)['mass']+row['mass_input'])

    def test_ballistic_slack_pickup_exact_homogeneous_strain(self):
        material=m.Material(hardening=5); n=16
        s=m.State(0,1,(.99,)*n,tuple(.4*((i+.5)/n-.5) for i in range(n)),0)
        for tick in range(1000):
            lb=(s.stretches[0],-.4-s.velocities[0]); rb=(s.stretches[-1],.4-s.velocities[-1])
            s,row=m.step(material,s,dt=.0001,new_a=0,new_b=1,left_boundary=lb,right_boundary=rb)
            self.assertLess(max(abs(l-(.99+.4*(tick+1)*.0001)) for l in s.stretches),1e-10)
        self.assertEqual(row['slack_cells'],0)
        self.assertAlmostEqual(row['peak_tension'],3.45,places=8)

    def test_periodic_entropy_and_momentum(self):
        material=m.Material(hardening=5); n=32
        s=m.State(0,1,tuple(1.02+.005*math.sin(2*math.pi*(i+.5)/n) for i in range(n)),(0.,)*n,0)
        initial=s.inventory(material)
        for _ in range(100):
            t,row=m.step(material,s,dt=.0001,new_a=0,new_b=1,left_boundary=(s.stretches[-1],s.velocities[-1]),right_boundary=(s.stretches[0],s.velocities[0]))
            self.assertGreaterEqual(row['numerical_energy_defect'],-1e-12); s=t
        self.assertAlmostEqual(s.inventory(material)['momentum'],initial['momentum'])
        self.assertLess(s.inventory(material)['energy'],initial['energy'])

    def test_reject_inversion_and_cfl(self):
        with self.assertRaises(m.EnergyError): m.State(0,1,(0.,1.),(0,0),0)
        s=m.State(0,1,(1.1,)*8,(0.,)*8,0)
        with self.assertRaises(m.EnergyError): m.step(m.Material(),s,dt=1,new_a=0,new_b=1,left_boundary=(1.1,0),right_boundary=(1.1,0))

    def test_dynamic_termination_picks_up_slack(self):
        model=m.termination.Model(cells=8,anchor=1.02,cable_viscosity=.01)
        s=m.termination.State(tuple(.99*(i+1)/8 for i in range(8)),(0.,)*8)
        initial=m.nodal_evaluate(model,s,5)['energy']
        self.assertEqual(m.nodal_evaluate(model,s,5)['slack_cells'],8)
        for _ in range(1000): s=m.nodal_step(model,s,.00002,5)
        row=m.nodal_evaluate(model,s,5)
        self.assertLess(row['slack_cells'],8); self.assertGreater(row['peak_tension'],0)
        self.assertLess(abs(initial-row['energy']-s.heat-s.release_energy),2e-6)

    def test_vectorized_matches_scalar_mixed_slack_and_taut(self):
        model=m.termination.Model(cells=64)
        positions=[]; x=0.
        for i in range(64): x+=(.99+.03*(i%2))/64; positions.append(x)
        s=m.termination.State(tuple(positions),tuple(.1*math.sin(i) for i in range(64)))
        a=m._nodal_evaluate_scalar(model,s,5); b=m.nodal_evaluate(model,s,5)
        for key in a:
            if key=='acceleration': self.assertLess(max(abs(x-y) for x,y in zip(a[key],b[key])),1e-10)
            else: self.assertAlmostEqual(a[key],b[key],places=10)

    def test_nonlinear_retention_event_energy(self):
        model=m.termination.Model(retention_force=4.01,damping=0,cable_viscosity=0)
        s=replace(model.equilibrium(),velocities=(0.,)*7+(-1.,))
        t=m.nodal_step(model,s,.0002)
        self.assertFalse(t.retained); self.assertTrue(0<t.release_time<.0002)
        self.assertLess(abs(m.nodal_evaluate(model,s)['energy']-m.nodal_evaluate(model,t)['energy']-t.heat-t.release_energy),1e-10)

    def test_newly_activated_wave_speed_is_resolved(self):
        s=m.State(0,1,(.99,)*8,tuple(.4*((i+.5)/8-.5) for i in range(8)),0)
        with self.assertRaises(m.EnergyError): m.step(m.Material(),s,dt=1,new_a=0,new_b=1,left_boundary=(.99,-.225),right_boundary=(.99,.225))


if __name__=='__main__': unittest.main()
