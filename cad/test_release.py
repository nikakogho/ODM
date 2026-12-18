"""Fast release checks. Use temporary plans so tests never consume an attempt."""
from collections import Counter
import json
from pathlib import Path
import struct
import tempfile
import unittest

from claim import claim

HERE = Path(__file__).resolve().parent


class ReleaseTests(unittest.TestCase):
    def test_attempts(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'plan.json'
            original = dict(limit=3, attempts=[], milestones=[
                dict(task=i, state='open') for i in range(4)])
            path.write_text(json.dumps(original))
            for i in range(3):
                self.assertEqual(claim(path)['task'], i)
                with self.assertRaises(SystemExit):
                    claim(path)
                plan = json.loads(path.read_bytes())
                self.assertEqual(len(plan['attempts']), i+1)
                plan['milestones'][i]['state'] = 'done'
                path.write_text(json.dumps(plan))
            with self.assertRaises(SystemExit):
                claim(path)

    def test_release(self):
        records = json.loads((HERE/'report.json').read_bytes())
        self.assertEqual(set(records), {'short','tall'})
        for tag, case in records.items():
            with self.subTest(tag=tag):
                data = (HERE/(tag+'.glb')).read_bytes()
                magic, v, size, n, kind = struct.unpack_from('<4sIII4s', data)
                self.assertEqual((magic,v,size,kind),(b'glTF',2,len(data),b'JSON'))
                doc = json.loads(data[20:20+n])
                self.assertEqual(doc['buffers'][0]['byteLength'],len(data)-28-n)
                layers = Counter(node['extras']['layer'] for node in doc['nodes'])
                self.assertEqual(layers,case['layers'])
                self.assertEqual(layers['garment'],12)
                self.assertEqual(case['stepSolids'],sum(layers.values())-layers['body']-12)
                step = (HERE/(tag+'.step')).read_text('ascii')
                for node in doc['nodes']:
                    if node['extras']['layer'] != 'body':
                        self.assertTrue(node['name'] in step, node['name'])
                self.assertEqual(case['packagePairsChecked'],297)
                self.assertEqual(case['touchOrOverlap'],[
                    dict(parts=['storage_minusX','storage_plusX'],overlapMm3=0)])
                budget = case['ledger']
                self.assertAlmostEqual(sum(row['kg'] for row in budget['rows'])+
                                       budget['unassignedKg'], budget['modelKg'],places=5)
                self.assertAlmostEqual(sum(row['usd'] for row in budget['rows']
                                           if row['usd'] is not None)+budget['paidUsd'],budget['withPaidUsd'])
                self.assertIsNone(budget['completeUsd'])
                self.assertIsNone(budget['installedKg'])
