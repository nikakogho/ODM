import unittest
from scripts import carrier_locked_interval as interval
from scripts.test_carrier_current_join import fixture


class SolverStatisticsTests(unittest.TestCase):
    def test_statistics_separate_solver_and_passive_checks(self):
        m=fixture(); y=interval.current.initial(m,speed=0.)
        for method in ('RK45','Radau'):
            _,row=interval.advance(m,y,.00001,brake=True,method=method,maximum_step=.00001)
            self.assertEqual(row['calls'],row['integration_calls']+row['quadrature_calls'])
            self.assertGreater(row['accepted_steps'],0)
            self.assertGreater(row['quadrature_calls'],0)
            self.assertLessEqual(row['nfev'],row['integration_calls'])
            self.assertGreaterEqual(row['njev'],int(method=='Radau'))
            self.assertGreaterEqual(row['nlu'],int(method=='Radau'))


if __name__=='__main__':unittest.main()
