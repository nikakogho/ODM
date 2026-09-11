"""Never report trajectory parity for different applied brake commands."""
import unittest
from copy import deepcopy
from scripts.assess_implicit_supported import assess


class AssessmentTests(unittest.TestCase):
    def setUp(self):
        self.a=dict(model={},state=dict(time=.001,physical=[0.],numerical_defect=0.),brake_capacity_Nm=150.)
        self.b=dict(model={},duration=.001,initial_body_velocity=0.,final_state=[0.],numerical_defect=0.,brake_capacity=150.)

    def test_matching(self):
        self.assertTrue(assess(self.a,self.b)['passed'])

    def test_different_or_missing_command(self):
        for change in ('different','missing'):
            b=deepcopy(self.b)
            if change=='different':b['brake_capacity']=100.
            else:del b['brake_capacity']
            with self.assertRaises(ValueError):assess(self.a,b)


if __name__=='__main__':unittest.main()
