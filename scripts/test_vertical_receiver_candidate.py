import unittest
from dataclasses import replace
from pathlib import Path
import numpy as np
from scripts import receiver_design_inputs as inputs,receiver_initial_state as initial
from scripts import vertical_receiver_candidate as candidate,stationary_receiver_residuals as stationary


def fixture():
    root=Path('work/r30-initial-parameter-checks-v4')
    m,_=inputs.parse((root/'reference-design.json').read_bytes())
    y,_,doc=initial.parse((root/'reference-initial.json').read_bytes(),m)
    return m,y,doc['command']


class Tests(unittest.TestCase):
    def setUp(self):
        self.m,self.y,self.cmd=fixture();self.evaluate=candidate.evaluator()
        self.kw=dict(duty=float(self.cmd['duty']),caps=tuple(self.cmd['capacities_Nm']),**{k:self.cmd[k] for k in ('connected','isolated','dump')})
    def test_corrected_cable_and_retained_preload_mismatch(self):
        y=self.y.copy();dy,row=self.evaluate(self.m,y,**self.kw);n=self.m.base.drive.mechanical.cells
        self.assertLess(max(abs(dy[24:24+3*n])),1e-8);self.assertLess(max(abs(dy[24+3*n:24+6*n])),1e-6)
        result=stationary.assess(self.m,y,dy,row,self.kw['caps'])
        self.assertFalse(result['instantaneous_hold_targets_met'])
        self.assertIn('terminal_acceleration_m_s2',result['failed_targets'])
        np.testing.assert_array_equal(y,self.y)
    def test_no_default_or_global_mutation(self):
        original=initial.receiver.evaluate(self.m,self.y,**self.kw)
        self.evaluate(self.m,self.y,**self.kw)
        after=initial.receiver.evaluate(self.m,self.y,**self.kw)
        np.testing.assert_array_equal(original[0],after[0]);self.assertEqual(original[1]['accounted'],after[1]['accounted'])
    def test_independent_total_linear_momentum_rate(self):
        dy,row=self.evaluate(self.m,self.y,**self.kw);dt=1e-4
        # Positive heat offset allows a symmetric derivative evaluation without
        # constructing negative accumulated heat in the backwards probe.
        y=self.y.copy();d=self.m.base.drive_size;y[d-9:d]=10.;y[-2:]=10.
        left=initial.receiver.evaluate(self.m,y-dt*dy,**self.kw)[1]['momentum']
        right=initial.receiver.evaluate(self.m,y+dt*dy,**self.kw)[1]['momentum']
        expected=row['total_mass']*np.array(self.m.base.drive.mechanical.carrier.gravity)+row['receiver_force']
        np.testing.assert_allclose((right-left)/(2*dt),expected,atol=1e-7,rtol=0.)
    def test_full_accounted_energy_directional_derivative(self):
        y=self.y.copy();d=self.m.base.drive_size;y[d-9:d]=10.;y[-2:]=10.
        dy,row=self.evaluate(self.m,y,**self.kw);errors=[]
        for dt in (1e-3,5e-4,2.5e-4):
            left=initial.receiver.evaluate(self.m,y-dt*dy,**self.kw)[1]['accounted']
            right=initial.receiver.evaluate(self.m,y+dt*dy,**self.kw)[1]['accounted']
            errors.append(abs((right-left)/(2*dt)+row['numerical_energy_defect_rate']))
        self.assertLess(max(errors),1e-5)
    def test_wrong_slot_or_nonvertical_field_refused(self):
        m=self.m;m=replace(m,base=replace(m.base,drive=replace(m.base.drive,mechanical=replace(m.base.drive.mechanical,flux='scalar'))))
        with self.assertRaises(ValueError):self.evaluate(m,self.y,**self.kw)
        y=self.y.copy();y[24]=.001
        with self.assertRaises(ValueError):self.evaluate(self.m,y,**self.kw)

    def test_transverse_velocity_probe_is_explicitly_outside_domain(self):
        for index in (9,21,24+3*self.m.base.drive.mechanical.cells):
            y=self.y.copy();y[index]=1e-6
            with self.subTest(index=index),self.assertRaisesRegex(ValueError,'Vertical endpoint/material velocities'):
                self.evaluate(self.m,y,**self.kw)


if __name__=='__main__':unittest.main()
