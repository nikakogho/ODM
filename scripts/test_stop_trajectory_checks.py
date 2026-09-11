import unittest
from scripts import stop_trajectory_checks as c


def trace(times):
    return [dict(time=t,**{k:0. for k in c.LIMITS}) for t in times]


class StopTrajectoryTests(unittest.TestCase):
    def test_identical_and_linear_interpolation(self):
        a=trace([.1,.2,.3]);b=trace([.05,.15,.25,.3])
        for rows in (a,b):
            for row in rows:
                for k in c.LIMITS:row[k]=row['time']*2
        self.assertTrue(c.compare(a,b)['passed'])

    def test_hidden_transient_fails_despite_equal_endpoints(self):
        for field,limit in c.LIMITS.items():
            a=trace([.1,.2,.3]);b=trace([.1,.2,.3]);b[1][field]=2*limit
            self.assertFalse(c.compare(a,b)['checks'][field])

    def test_missing_window_nonfinite_and_repeated_time_rejected(self):
        a=trace([.1,.2,.3])
        bad=[trace([.2,.3]),trace([.1,.2]),trace([.1,.1,.3]),trace([.1,float('nan'),.3]),[]]
        for rows in bad:
            with self.assertRaises(ValueError):c.compare(a,rows)


if __name__=='__main__':unittest.main()
