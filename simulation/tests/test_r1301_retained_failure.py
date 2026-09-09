"""The actual failed fine-mesh step, not just a small contact surrogate."""
import hashlib
import json
from pathlib import Path
import time
import unittest
import numpy as np
from simulation.scripts.r13_radau_rotor import Model
from simulation.scripts.r13_monolithic_coulomb import step


class RetainedFineMeshFailureTests(unittest.TestCase):
    def test_actual_step_recovers_with_warm_and_cold_guesses(self):
        root=Path(__file__).resolve().parents[2]
        report=json.loads((root/'simulation/results/r13-certified-cold-retry-mesh128/summary.json').read_bytes())
        raw=(root/'simulation/results/r13-prepared-40N-three-mesh-family/summary.json').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),report['fixture_sha256'])
        row=next(r for r in report['rows'] if r['mesh']==128 and r['dt']==2.5e-6)
        self.assertEqual(len(row['trace']),2170); self.assertIsNotNone(row['failure'])
        fixture=next(f for f in json.loads(raw)['rows'] if f['mesh']==128)
        rest=np.array(fixture['reference_lengths']); initial=np.array(fixture['positions']); mass=np.zeros(len(initial))
        mass[:-1]+=.5*.015*rest; mass[1:]+=.5*.015*rest; mass[[0,-1]]+=.01
        external=np.zeros_like(initial); external[-1]=report['tail_force_N']*(initial[-1]-initial[-2])/np.linalg.norm(initial[-1]-initial[-2])
        model=Model(rest,mass,pinned=(0,),external_forces=external)
        x=np.array(row['final_positions']); v=np.array(row['final_velocity']); original=x.copy()
        torque=report['amplitude_Nm']*np.sin(np.pi*(len(row['trace'])+1)*row['dt']/row['duration'])**2
        results=[]
        for guess in (row['final_impulse_guess'],None):
            result=step(model,x,v,row['angle'],row['omega'],row['dt'],torque=torque,
                        tolerance=row['root_tolerance_m_s'],solver='banded',deadline=time.perf_counter()+120.,impulse_guess=guess)
            self.assertLessEqual(result.residual_m_s,row['root_tolerance_m_s'])
            self.assertLess(abs(result.energy_defect_J),1e-12)
            self.assertGreaterEqual(result.friction_heat_J,-1e-12)
            results.append(result)
        np.testing.assert_array_equal(x,original)
        np.testing.assert_allclose(results[0].velocity,results[1].velocity,atol=1e-7,rtol=0)
        self.assertAlmostEqual(results[0].omega,results[1].omega,delta=1e-7)
