import copy,unittest
from scripts import n09_fault_boundary as b
from scripts.test_n09_assembly_compare import fixture


def result():
    r=fixture();r.update(kind='brake_release_to_fault_limit',terminal_event='fault_descent_exceeded',engineering_outcome='descent_limit_exceeded',fault_limit_m=.15,accepted_end_s=.025)
    terminal=copy.deepcopy(r['frames'][-1]);terminal['time_s']=.025;terminal['q'][-7]=-.15;r['frames'].append(terminal)
    return r


class Tests(unittest.TestCase):
    def test_prefix_and_exact_event_are_both_checked_without_mutating_receipts(self):
        a=result();original=copy.deepcopy(a);other=copy.deepcopy(a);other['accepted_end_s']+=.00001;other['frames'][-1]['time_s']+=.00001
        report=b.compare(a,other)
        self.assertTrue(report['passed']);self.assertEqual(report['common_prefix_end_s'],.02);self.assertEqual(a,original)
        other['accepted_end_s']+=.001;other['frames'][-1]['time_s']+=.001
        self.assertFalse(b.compare(a,other)['passed'])

    def test_terminal_force_direction_and_unobserved_terminal_velocity_fail(self):
        a=result();other=copy.deepcopy(a);other['frames'][-1]['outputs']['receiver_force_vector_N']=[100.,0.,0.]
        self.assertFalse(b.compare(a,other)['passed'])
        other=copy.deepcopy(a);other['frames'][-1]['v'][1]=.006
        self.assertFalse(b.compare(a,other)['passed'])

    def test_failed_case_stale_source_and_changed_threshold_rejected(self):
        a=result()
        for key,value in (('completed',False),('sources_unchanged',False),('fault_limit_m',.2),('engineering_outcome','safe')):
            other=copy.deepcopy(a);other[key]=value
            with self.assertRaises(ValueError):b.compare(a,other)
        other=copy.deepcopy(a);other['frames'][-1]['q'][-7]=-.1
        with self.assertRaisesRegex(ValueError,'Actual threshold'):b.compare(a,other)


if __name__=='__main__':unittest.main()
