import unittest
from pathlib import Path
import numpy as np
from scripts import stationary_receiver_residuals as audit,receiver_design_inputs as inputs


class Tests(unittest.TestCase):
    def setUp(self):
        self.model=inputs.parse(Path('work/r30-initial-parameter-checks-v4/tilted_equipment_compact-design.json').read_bytes())[0]
        self.y=np.zeros(self.model.size);self.dy=self.y.copy()
        self.row=dict(modes=(0,2),slip=(0.,0.),port_forces=(2.,0.),closure=(0.,0.,0.))
    def assess(self):return audit.assess(self.model,self.y,self.dy,self.row,(3.,0.))
    def test_nonzero_heat_and_chemical_drain_are_not_stationarity_targets(self):
        d=self.model.base.drive_size;self.dy[d-9:d]=np.arange(9);self.dy[-2:]=[9.,10.];self.dy[d-10]=-.001
        r=self.assess();self.assertTrue(r['instantaneous_hold_targets_met']);self.assertEqual(r['nonstationary_ledgers']['physical_heat_rates_W'],list(range(11)))
        self.assertEqual(r['nonstationary_ledgers']['chemical_ocv_derivative_V_s'],-.001)
    def test_partition_and_units(self):
        d=self.model.base.drive_size;n=self.model.base.drive.mechanical.cells;p=self.model.base.person.size
        for index,key in ((9,'equipment_translation_acceleration_m_s2'),(12,'equipment_rotation_coordinate_acceleration_rad_s2'),(15,'payout_acceleration_m_s2'),(16,'rotor_acceleration_rad_s2'),(21,'terminal_acceleration_m_s2'),(24,'cable_gradient_derivative_per_s'),(24+3*n,'cable_material_acceleration_m_s2'),(d-12,'current_derivative_A_s'),(d-11,'bus_derivative_V_s'),(d+p,'person_translation_acceleration_m_s2'),(d+p+3,'person_rotation_coordinate_acceleration_rad_s2')):
            self.dy[:]=0.;self.dy[index]=1.
            with self.subTest(key=key):self.assertEqual(self.assess()['failed_targets'],[key])
    def test_moving_state_is_not_stationary_even_with_zero_acceleration(self):
        self.y[9]=.01;self.assertEqual(self.assess()['failed_targets'],['equipment_translation_rate_m_s'])
    def test_capacity_slip_closure_and_negative_heat_refuse(self):
        self.row.update(port_forces=(4.,0.),slip=(.01,0.),closure=(.1,0.,0.));self.dy[-1]=-1.
        r=self.assess();self.assertFalse(r['instantaneous_hold_targets_met'])
        for key in ('port_capacity','locked_port_slip_rad_s','closure_m','nonnegative_physical_heat'):self.assertIn(key,r['failed_targets'])
    def test_nonfinite_or_incomplete_refused_and_no_alias(self):
        r=self.assess();r['limits']['closure_m']=999.;self.assertEqual(audit.LIMITS['closure_m'],1e-9)
        self.dy[0]=float('nan')
        with self.assertRaises(ValueError):self.assess()
        self.dy=np.zeros(3)
        with self.assertRaises(ValueError):self.assess()


if __name__=='__main__':unittest.main()
