"""Fast release checks. Use temporary plans so tests never consume an attempt."""
from collections import Counter
import json
from pathlib import Path
import struct
import tempfile
import unittest

from claim import claim
import numpy as np
from layout import DESIGN, arrange, intersects, poses, read, screen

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
                n=case['stepSolids']
                self.assertEqual(case['packagePairsChecked'],n*(n-1)//2)
                self.assertTrue(all(pair['overlapMm3']==0 for pair in case['touchOrOverlap']))
                self.assertLess(case['equipmentBoundsMm'][0],700)
                self.assertGreater(case['storage']['insetPerSideL'],case['storage']['oldProjectionL'])
                self.assertIsNone(case['storage']['usableCapacityL'])
                self.assertEqual(case['revision'], DESIGN['revision'])
                for layer,stock in read('box-audit')['boxes'].items():
                    parts=[p for p in case['parts'] if p['layer']==layer]
                    self.assertEqual(len(parts),stock['quantity'])
                    for part in parts:
                        self.assertEqual(sorted(part['sizeMm']),sorted(stock['mm']))
                budget = case['ledger']
                self.assertAlmostEqual(sum(row['kg'] for row in budget['rows']
                                           if row['kg'] is not None),budget['assignedReferenceKg'])
                self.assertIsNone(next(r['kg'] for r in budget['rows'] if r['layer']=='carrier'))
                self.assertAlmostEqual(sum(row['usd'] for row in budget['rows']
                                           if row['usd'] is not None)+budget['paidUsd'],budget['withPaidUsd'])
                self.assertIsNone(budget['completeUsd'])
                self.assertIsNone(budget['installedKg'])

    def test_screen(self):
        records = json.loads((HERE/'report.json').read_bytes())
        for tag,case in records.items():
            scenes = poses(tag)
            parts = arrange(scenes[0],DESIGN['layout']['setbackMm'])
            self.assertEqual(parts,case['parts'])
            self.assertEqual(len(case['poseHits']),17)
            self.assertEqual(screen(scenes,parts,case['marginMm']),case['poseHits'])
            self.assertEqual(screen(scenes,arrange(scenes[0])),case['originalHits'])
            self.assertEqual({k for k,h in case['originalHits'].items() if h},{'left-turn','left-bent'})
            self.assertFalse(any(case['poseHits'].values()))
            # Move only the outlet and its corridor, leaving the pods unchanged.
            waist = next(m for m in scenes[0]['panels'] if m['name']=='Waist')
            plate = next(p for p in parts if p['layer']=='carrier')
            gap = min(waist['xyz'][2::3])-plate['centreMm'][2]-plate['sizeMm'][2]/2
            self.assertAlmostEqual(gap,10.85 if tag=='short' else 6.38,places=2)
            for advance in (15,30):
                alt = arrange(scenes[0],case['setbackMm']-advance)
                trial = [b if a['layer'] in ('turn','exit') else a for a,b in zip(parts,alt,strict=True)]
                flags = screen(scenes,trial,case['marginMm'])
                expected = set()
                if tag=='tall' or advance==30:
                    expected.add('left-turn')
                if tag=='tall' and advance==30:
                    expected.add('left-bent')
                self.assertEqual({k for k,v in flags.items() if v},expected)

    def test_triangle_box(self):
        # No triangle vertex is inside. A grazing face is still a hit.
        tri = np.array([[[-4,-4,1],[4,-4,1],[0,4,1]]],float)
        self.assertTrue(intersects(tri,np.zeros(3),np.ones(3)))
        self.assertFalse(intersects(tri+[0,0,.001],np.zeros(3),np.ones(3)))
        # Overlapping coordinate extents with an oblique separating plane.
        misses = np.array([[[0,4,0],[4,0,0],[4,4,1]]],float)
        self.assertFalse(intersects(misses,np.zeros(3),np.ones(3)))
