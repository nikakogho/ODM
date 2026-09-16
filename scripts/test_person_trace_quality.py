import unittest
from copy import deepcopy
from scripts.person_trace_quality import compare,motion,unpack


def sample():
    # Two-segment person, 8 cable cells: 84 drive + 9 q + 9 v + heat.
    return dict(cells=8,duration=.1,samples=[[0.]*103 for _ in range(3)],rows=[dict(time=.05),dict(time=.1)])


class TraceTests(unittest.TestCase):
    def test_identical_and_transverse_difference_not_hidden(self):
        a=sample();b=deepcopy(a);self.assertTrue(compare(a,b)['passed'])
        b['samples'][1][84]=.002
        self.assertFalse(compare(a,b)['passed']);self.assertAlmostEqual(motion(b)['maximum_transverse_displacement_m'],.002)

    def test_rotation_and_rate_errors_checked(self):
        for slot in (87,96):
            a=sample();b=deepcopy(a);b['samples'][1][slot]=.1
            self.assertFalse(compare(a,b)['passed'])

    def test_mismatched_or_truncated_clock_rejected(self):
        a=sample()
        for change in ('missing','time','nan','shape'):
            b=deepcopy(a)
            if change=='missing':b['samples'].pop()
            if change=='time':b['rows'][0]['time']=.06
            if change=='nan':b['samples'][1][84]=float('nan')
            if change=='shape':b['samples'][1].pop()
            with self.subTest(change=change),self.assertRaises(ValueError):compare(a,b)


if __name__=='__main__':unittest.main()
