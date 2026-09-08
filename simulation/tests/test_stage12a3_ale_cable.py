import unittest
from simulation.src.odm_sim import stage12a3_ale_cable as m


class AleCableTests(unittest.TestCase):
    def uniform(self,v=.2): return m.State(-.5,.5,(1.03,)*16,(v,)*16,-.515)

    def test_uniform_state_geometric_conservation(self):
        material=m.Material(); old=self.uniform()
        for direction in (-1,0,1):
            new,ledger=m.step(material,old,dt=.0001,new_a=old.a-direction*.0001,new_b=old.b,
                left_boundary=(1.03,.2),right_boundary=(1.03,.2))
            for l,v in zip(new.stretches,new.velocities):
                self.assertAlmostEqual(l,1.03,places=13); self.assertAlmostEqual(v,.2,places=13)
            self.assertAlmostEqual(new.positions[-1],old.positions[-1]+.2*.0001,places=13)
            self.assertLess(abs(ledger['numerical_energy_defect']),1e-13)

    def test_uniform_throughflow_mesh_translation(self):
        old=self.uniform(); new,_=m.step(m.Material(),old,dt=.0001,new_a=-.5001,new_b=.4999,left_boundary=(1.03,.2),right_boundary=(1.03,.2))
        self.assertAlmostEqual(new.b-new.a,1)
        self.assertAlmostEqual(new.left_position-old.left_position,(.2-1.03)*.0001)

    def test_force_gradient_drives_motion(self):
        old=m.State(0,1,(1.02,1.02,1.04,1.04),(0,)*4,0)
        new,_=m.step(m.Material(),old,dt=.0001,new_a=0,new_b=1,left_boundary=(1.02,0),right_boundary=(1.04,0))
        self.assertGreater(max(new.velocities),0)
        self.assertNotEqual(new.stretches,old.stretches)

    def test_mass_momentum_and_geometry_balances(self):
        for payout in (-2,0,2):
            r=m.wave_case(64,payout=payout)
            self.assertLess(r['maximum_mass_residual'],1e-12)
            self.assertLess(r['maximum_momentum_residual'],1e-12)
            self.assertLess(r['maximum_position_error'],.0002)
            self.assertGreaterEqual(r['minimum_step_energy_defect'],-1e-12)

    def test_wave_mesh_refinement(self):
        rows=[m.wave_case(n) for n in (32,64,128)]
        for a,b in zip(rows,rows[1:]):
            for key in ('strain_l1_error','velocity_l1_error','maximum_position_error','numerical_energy_defect'):
                self.assertLess(b[key],.65*a[key],key)

    def test_energy_defect_not_hidden(self):
        r=m.wave_case(32)
        self.assertGreater(r['numerical_energy_defect'],1e-5)
        self.assertAlmostEqual(r['samples'][-1]['raw_energy_balance_error'],r['numerical_energy_defect'],places=12)

    def test_fixed_material_limit_against_exact_wave(self):
        r=m.wave_case(128,payout=0)
        self.assertLess(r['strain_l1_error'],.00012)
        self.assertEqual(r['samples'][-1]['length'],1)

    def test_velocity_boost(self):
        states=[]
        for boost in (0,3):
            old=self.uniform(.2+boost)
            states.append(m.step(m.Material(),old,dt=.0001,new_a=-.5001,new_b=.5,
                left_boundary=(1.03,.2+boost),right_boundary=(1.03,.2+boost))[0])
        for a,b in zip(states[0].stretches,states[1].stretches): self.assertAlmostEqual(a,b,places=13)
        for a,b in zip(states[0].velocities,states[1].velocities): self.assertAlmostEqual(b-a,3,places=12)

    def test_zero_amplitude_face(self):
        r=m.face(m.Material(),(1.03,.2),(1.03,.2),-.5)
        self.assertAlmostEqual(r['stretch_flux'],-.2+.5*1.03)
        self.assertAlmostEqual(r['momentum_flux'],-3+.5*.2*.2)

    def test_bad_cfl_and_collapse_rejected(self):
        for dt,a,b in ((1,-.5,.5),(.001,.5,.5),(.0001,float('nan'),.5)):
            with self.assertRaises(m.EnergyError): m.step(m.Material(),self.uniform(),dt=dt,new_a=a,new_b=b,left_boundary=(1.03,.2),right_boundary=(1.03,.2))

    def test_slack_rejected_not_clamped(self):
        with self.assertRaises(m.EnergyError): m.State(0,1,(.99,1.03),(0,0),0)
        with self.assertRaises(m.EnergyError): m.face(m.Material(),(1.01,10),(1.01,-10),0)

    def test_invalid_material_and_sizes(self):
        with self.assertRaises(m.EnergyError): m.Material(ea=0)
        with self.assertRaises(m.EnergyError): m.State(0,1,(1.03,)*2,(0,),0)


if __name__=='__main__': unittest.main()
