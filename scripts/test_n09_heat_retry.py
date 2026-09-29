import unittest
from unittest.mock import patch
from scripts import n05_stiff_interval as s


class Tests(unittest.TestCase):
    def test_refines_same_state_against_fixed_requested_gate(self):
        state=object();seen=[]
        def attempt(m,e,actual,duration,**kwargs):
            self.assertIs(actual,state);seen.append(kwargs)
            if len(seen)==1:raise s.HeatConsistencyError(1.2e-7,kwargs['heat_error_limit'],kwargs['tolerance'],10,4,1)
            return state,dict(calls=8,heat_quadrature_correction_J=1.03e-8,elapsed_s=0.)
        with patch.object(s,'_advance',attempt):end,row=s.advance(None,None,state,.01,tolerance=1e-8)
        self.assertEqual([k['tolerance'] for k in seen],[1e-8,1e-9])
        self.assertEqual([k['heat_error_limit'] for k in seen],[1e-7,1e-7])
        self.assertEqual(row['calls'],18);self.assertEqual(len(row['numerical_attempts']),2)
        self.assertFalse(row['numerical_attempts'][0]['accepted']);self.assertTrue(row['numerical_attempts'][1]['accepted'])

    def test_does_not_retry_unrelated_failure(self):
        with patch.object(s,'_advance',side_effect=ValueError('negative passive rate')) as call:
            with self.assertRaisesRegex(ValueError,'negative passive'):s.advance(None,None,None,.01)
            self.assertEqual(call.call_count,1)

    def test_exhaustion_is_failure_not_acceptance(self):
        error=s.HeatConsistencyError(1e-3,1e-7,1e-8,10,4,1)
        with patch.object(s,'_advance',side_effect=error) as call:
            with self.assertRaises(s.HeatConsistencyError):s.advance(None,None,None,.01,heat_refinements=1)
            self.assertEqual(call.call_count,2)
        with self.assertRaises(ValueError):s.advance(None,None,None,.01,heat_refinements=10)


if __name__=='__main__':unittest.main()
