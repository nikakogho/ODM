import unittest
from simulation.src.odm_sim import r13_positive_clutch_reference as model
from simulation.scripts.r13_clutch_adaptive_reference import step


class AdaptiveClutchTests(unittest.TestCase):
    def test_free_rotors_exact_and_restart(self):
        p=model.Parameters(); state=model.State(); loads=lambda t,q,v:(.1,-.1,0.)
        for _ in range(4): state,_=step(p,state,1e-5,loads)
        saved=state
        for _ in range(4): state,_=step(p,state,1e-5,loads)
        resumed=saved
        for _ in range(4): resumed,_=step(p,resumed,1e-5,loads)
        self.assertEqual(state,resumed)
        self.assertAlmostEqual(state.v[0],.1/p.input_inertia_kg_m2*8e-5)

    def test_budget_failure_does_not_modify_original(self):
        p=model.Parameters(); state=model.State(); loads=lambda t,q,v:(1.,-1.,100.)
        with self.assertRaises(RuntimeError): step(p,state,.001,loads,energy_error_rate=1e-15,max_depth=0)
        self.assertEqual(state,model.State())

    def test_crossing_preserves_global_energy_error_budget(self):
        p=model.Parameters(); state=model.State(q=(.0049,0.,.003),v=(2.,0.,0.)); loads=lambda t,q,v:(0.,0.,0.)
        final,stats=step(p,state,.0001,loads)
        error=model.energy(p,final)-model.energy(p,state)+final.heat_J-state.heat_J
        self.assertLessEqual(abs(error),5e-7*.0001+stats['roundoff_allowance_J'])
        self.assertLessEqual(stats['absolute_energy_defect_J'],5e-7*.0001+stats['roundoff_allowance_J'])
        self.assertGreater(stats['peak_contact_torque_Nm'],0.)

    def test_nonfinite_tolerance_rejected(self):
        for tolerance in (float('nan'),float('inf'),0.,-1.,True):
            with self.assertRaises(ValueError): step(model.Parameters(),model.State(),1e-5,lambda t,q,v:(0.,0.,0.),energy_error_rate=tolerance)


if __name__=='__main__': unittest.main()
