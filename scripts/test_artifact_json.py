import unittest,json
import numpy as np
from scripts.artifact_json import dumps


class ArtifactJSONTests(unittest.TestCase):
    def test_numpy_predicates_and_arrays_roundtrip(self):
        doc=json.loads(dumps(dict(passed=np.bool_(True),count=np.int64(3),rows=np.array([1.,2.]))));self.assertIs(doc['passed'],True);self.assertEqual(doc['count'],3);self.assertEqual(doc['rows'],[1.,2.])

    def test_unsupported_and_nonfinite_data_rejected(self):
        for value in (float('nan'),np.array([float('inf')]),{1:'wrong'},1j):
            with self.subTest(value=value),self.assertRaises((ValueError,TypeError)):dumps(value)


if __name__=='__main__':unittest.main()
