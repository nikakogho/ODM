import copy
import json
from pathlib import Path
import unittest
import numpy as np
from scipy.linalg import expm
from scripts import n10_rotor_sync_reference as a


class Tests(unittest.TestCase):
    def model(self):return json.loads(Path('work/n10-continuous-retrieve-v1/summary.json').read_bytes())['model']
    def test_isolated_open_gap_matches_independent_linear_circuit(self):
        m=self.model();m['mesh_contact']['backlash_rad']=100.
        origin=np.array([0.,0.,.01,-.02,.03]);times=np.linspace(0.,.1,21)
        history,receipt=a.integrate(m,origin,times)
        self.assertTrue(receipt['passed'])
        c=a.r08_circuit.Circuit(**m['electrical']['gear']['circuit']);g=m['electrical']['gear'];Jg=m['mechanical']['gear_axial_inertia']
        A=np.zeros((5,5));A[0,2]=A[1,3]=1.;A[2,2]=-c.viscous/c.inertia;A[2,4]=c.kt/c.inertia
        A[3,3]=-g['output_viscous']/Jg;A[4,2]=-c.kt/c.inductance;A[4,4]=-(c.motor_resistance+c.snubber_resistance)/c.inductance
        expected=np.array([expm(A*t)@origin for t in times]);np.testing.assert_allclose(history[:,:5],expected,atol=1e-10,rtol=0.)
    def test_powered_zero_current_feedback_and_state_not_reset(self):
        m=self.model();origin=np.array([0.,0.,.01,-.02,.03]);rhs,energy,parts=a.system(m,origin,lambda y:0.)
        y=np.r_[origin,0.,0.];r=rhs(0.,y);c=m['electrical']['gear']['circuit']
        expected=-(c['motor_resistance']+c['esc_resistance']+m['electrical']['current_gain'])*origin[4]/c['inductance']
        self.assertAlmostEqual(r[4],expected);np.testing.assert_array_equal(y[:5],origin)
        self.assertGreater(energy(y),0.)
    def test_mismatched_rotor_inventory_rejected(self):
        m=self.model();m['mechanical']['gear_axial_inertia']*=2
        with self.assertRaises(ValueError):a.system(m,np.zeros(5))

    def test_passive_terminal_short_has_no_supplied_work_or_energy_injection(self):
        m=self.model();origin=np.array([0.,0.,.01,-.02,.03]);times=np.linspace(0.,.1,21)
        history,r=a.integrate(m,origin,times,controller='short');self.assertTrue(r['passed'])
        self.assertEqual(r['maximum_terminal_voltage_V'],0.);self.assertTrue(np.all(history[:,6]==0.))
        _,energy,_=a.system(m,origin,'short');self.assertLess(energy(history[-1]),energy(history[0]))
        with self.assertRaisesRegex(RuntimeError,'review budget'):a.integrate(m,origin,times,deadline=0.)


if __name__=='__main__':unittest.main()
