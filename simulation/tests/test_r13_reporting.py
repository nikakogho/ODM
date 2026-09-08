import json
import unittest
import numpy as np
from simulation.src.odm_sim import r13_reporting as m


class ReportingTests(unittest.TestCase):
    def test_numpy_gate_and_nested_arrays_are_real_json_types(self):
        result=json.loads(m.dumps({'gates':{'pass':np.bool_(True),'fail':np.bool_(False)},'samples':np.array([1.,2.]),'count':np.int64(2),'tuple':(np.float64(.5),)}))
        self.assertIs(result['gates']['pass'],True); self.assertIs(result['gates']['fail'],False)
        self.assertEqual(result['samples'],[1.,2.]); self.assertEqual(result['count'],2)

    def test_invalid_numeric_evidence_is_not_silently_stringified(self):
        for value in (float('nan'),float('inf'),np.array([np.nan])):
            with self.assertRaises(ValueError): m.dumps({'value':value})
        for value in (complex(1,2),object(),{1:'not a string key'}):
            with self.assertRaises(TypeError): m.dumps({'value':value})
