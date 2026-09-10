from dataclasses import replace
import copy
import json
import unittest
import numpy as np
from scipy.linalg import expm
from simulation.src.odm_sim import r14_electrical_transfer as j
from simulation.src.odm_sim import r14_transfer_1d as t
from simulation.src.odm_sim import r30_winding_inputs as inputs
from simulation.src.odm_sim import r08_geared_circuit as g


class ElectricalTransferTests(unittest.TestCase):
    def model(self,**changes):
        m=j.from_inputs(inputs.reference())
        return replace(m,transfer=replace(m.transfer,**changes))

    def test_physical_rotors_owned_once(self):
        m=self.model();self.assertEqual(m.transfer.drive_output_referred_inertia,.0088)
        with self.assertRaises(ValueError):replace(m,transfer=replace(m.transfer,drive_output_referred_inertia=.06))
        s=j.initial(m);r=t.geometry(m.transfer,s.mechanical.paid)[0]
        q=replace(s,mechanical=replace(s.mechanical,drive_u=10*r),electrical=(0.,160.,0.,50.,50.)+(0.,)*8)
        self.assertAlmostEqual(j.accounted(m,q)-j.accounted(m,s),.5*.0088*100+.5*.0002*160**2,places=8)

    def test_fixed_duty_matches_independent_matrix_exponential(self):
        m=self.model(launch_peak_force=0.,clutch_capacity_nm=0.,dt=.00002)
        s=j.initial(m);r=t.geometry(m.transfer,s.mechanical.paid)[0]
        mass,a,f=g.network(m.gear,.1,0.,connected=True,dump=False,isolated=False)
        expected=expm(np.linalg.solve(mass,a)*.02)@np.array([0.,0.,0.,0.,50.,50.])
        for _ in range(1000):s=j.step(m,s,duty_override=.1)
        actual=np.array([s.electrical[0],s.electrical[1],s.mechanical.drive_u/r,s.electrical[2],s.electrical[3],s.electrical[4]])
        np.testing.assert_allclose(actual,expected,atol=1e-8,rtol=1e-8)
        self.assertLess(s.maximum_energy_residual,1e-6)

    def test_isolation_retains_current_and_dissipates_energy(self):
        m=self.model(launch_peak_force=0.,clutch_capacity_nm=0.,drive_off_time=0.,dt=.00002)
        s=j.initial(m);s=replace(s,electrical=(10.,0.,0.,50.,50.)+(0.,)*8)
        before=j.accounted(m,s);q=j.step(m,s)
        self.assertGreater(q.electrical[0],0.);self.assertLess(q.electrical[0],10.)
        self.assertEqual(q.electrical[4],50.);self.assertGreater(q.electrical[9],0.)
        self.assertAlmostEqual(j.accounted(m,q),before,places=7)

    def test_restart_includes_all_driver_and_latch_states(self):
        m=self.model();s=j.initial(m)
        for _ in range(100):s=j.step(m,s)
        doc=json.loads(json.dumps(j.snapshot(m,s)));q=j.restore(m,doc)
        for _ in range(100):s=j.step(m,s);q=j.step(m,q)
        self.assertEqual(s,q)
        bad=copy.deepcopy(doc);bad['payload']['state']['electrical'][0]+=1.
        with self.assertRaises(ValueError):j.restore(m,bad)
        with self.assertRaises(ValueError):j.restore(replace(m,current_limit=30.),doc)

    def test_bms_latches_without_erasing_bus_or_current(self):
        m=self.model(launch_peak_force=0.);s=j.initial(m)
        s=replace(s,electrical=(1.,0.,0.,40.,50.)+(0.,)*8)
        q=j.step(m,s);self.assertTrue(q.bms_open);self.assertNotEqual(q.electrical[0],0.)
        self.assertEqual(q.electrical[4],50.);self.assertTrue(j.step(m,q).bms_open)

    def test_domain_and_timestep_guards(self):
        m=self.model();s=j.initial(m)
        with self.assertRaises(ValueError):j.step(m,replace(s,electrical=(0.,)*13))
        with self.assertRaises(ValueError):j.step(m,s,duty_override=2.)
        with self.assertRaises(ValueError):replace(m,current_gain=100.)
        with self.assertRaises(ValueError):j.step(m,replace(s,bms_open=1))

    def test_reusable_port_rejects_incomplete_or_invalid_initial_states(self):
        m=self.model();e=j.initial(m).electrical
        for state,isolated,opened in (((),False,False),(e,1,False),(e,False,1),
                                      ((0.,)*13,False,False),((float('nan'),)+e[1:],False,False)):
            with self.assertRaises(ValueError):j.electrical_port(m,state,isolated=isolated,bms_open=opened)


if __name__=='__main__':unittest.main()
