import copy,json,unittest
from pathlib import Path
from scripts import vertical_hold_initializer as init
from scripts.test_vertical_receiver_candidate import fixture


def bounds():return dict(assembly_translation_y_m=[-.01,.01],current_A=[-100.,100.],bus_V=[40.,60.],motor_angle_rad=[-1.,1.],duty=[-1.,1.])


class Tests(unittest.TestCase):
    def setUp(self):
        self.m,_,_=fixture();self.doc=json.loads(Path('work/r30-initial-parameter-checks-v4/reference-initial.json').read_text())
    def test_real_point_and_fixed_input_ownership(self):
        original=copy.deepcopy(self.doc);result,report=init.solve(self.m,self.doc,bounds())
        self.assertTrue(report['accepted'],report['after']['failed_targets']);self.assertEqual(self.doc,original)
        self.assertTrue(report['fixed_state_coordinates_unchanged']);self.assertEqual(report['rank_scaled'],5)
        self.assertLess(report['after']['nonstationary_ledgers']['chemical_ocv_derivative_V_s'],0.)
        self.assertGreater(sum(report['after']['nonstationary_ledgers']['physical_heat_rates_W']),0.)
        for key in ('cable_gradients','drive_heat_J','ocv_V','equipment_v','person_v'):
            self.assertEqual(result['values'][key],original['values'][key])
    def test_inadequate_translation_bound_returns_rejection(self):
        b=bounds();b['assembly_translation_y_m']=[-1e-10,1e-10]
        _,report=init.solve(self.m,self.doc,b)
        self.assertFalse(report['accepted']);self.assertIn('terminal_acceleration_m_s2',report['after']['failed_targets'])
    def test_measured_or_moving_input_refused(self):
        doc=copy.deepcopy(self.doc);doc['provenance']['equipment_q']['status']='measured'
        with self.assertRaises(ValueError):init.solve(self.m,doc,bounds())
        doc=copy.deepcopy(self.doc);doc['values']['equipment_v'][0]=.01
        with self.assertRaises(ValueError):init.solve(self.m,doc,bounds())
    def test_bad_bounds_and_budget_refused(self):
        for pair in ([float('nan'),1.],[True,1.],[1.,1.],[2.,1.]):
            b=bounds();b['duty']=pair
            with self.assertRaises(ValueError):init.solve(self.m,self.doc,b)
        for budget in (0,201,True):
            with self.assertRaises(ValueError):init.solve(self.m,self.doc,bounds(),max_evaluations=budget)

    def test_unresolved_asymmetric_harness_load_is_not_accepted(self):
        doc=copy.deepcopy(self.doc);doc['values']['person_q'][0]+=.01
        _,report=init.solve(self.m,doc,bounds())
        self.assertFalse(report['accepted'])
        self.assertIn('person_translation_acceleration_m_s2',report['after']['failed_targets'])


if __name__=='__main__':unittest.main()
