import json,unittest
from scripts import screen_n10_restriction_sensitivity as a


class Tests(unittest.TestCase):
    def test_actual_case_receipt_serializes_without_numpy_booleans(self):
        m,*_=a.service.fixture();row=a.case(m,1.85e-5,.001,.7,1e-8)
        self.assertTrue(row['passed'])
        decoded=json.loads(json.dumps(row,allow_nan=False))
        self.assertEqual(decoded,row)
        self.assertTrue(all(type(x) is bool for x in row['checks'].values()))


if __name__=='__main__':unittest.main()
