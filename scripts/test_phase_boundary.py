"""Independent quaternion check and event ordering on published observations."""
from hashlib import sha256
import json
import math
import unittest

from scripts import phase_boundary as diag


class Boundary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(diag.OUTPUT.read_bytes())

    def test_archive(self):
        for path,digest in self.data['hashes'].items():
            self.assertEqual(sha256((diag.ROOT/path).read_bytes()).hexdigest(),digest)
        self.assertEqual(self.data['limit_rad'],.2)
        self.assertEqual(sum(t['paired'] for t in self.data['traces']),1889)

    def test_quaternions_and_status(self):
        ref = self.data['reference_q']
        changes,faults = [],[]
        for row in self.data['traces']:
            for e in row['events']:
                q = e['lower_q']
                product = sum(x*y for x,y in zip(q,ref,strict=True))
                cosine = abs(product)/(math.hypot(*q)*math.hypot(*ref))
                angle = 2*math.acos(min(1.,cosine))
                self.assertAlmostEqual(e['angle_rad'],angle,delta=1e-8)
                self.assertEqual(e['different'],e['frame']!=e['sensor'])
                self.assertEqual(e['sensor'][1]=='BODY_TILT_LIMIT',angle>self.data['limit_rad'])
                self.assertEqual(e['tick']*.000125,e['t_s'])
                if e['different']:
                    changes.append((row['kg'],row['sign'],e['t_s']))
                if e['frame'][1]!=e['sensor'][1]:
                    faults.append((row['kg'],row['sign'],e['tick']))
        self.assertEqual(len(changes),6)
        self.assertEqual(faults,[(120,1,32000)])

    @unittest.skipUnless((diag.study.TRACES/'receipts.json').exists(),'Full traces are local')
    def test_local_records(self):
        self.assertEqual(json.loads(json.dumps(diag.report())),self.data)
