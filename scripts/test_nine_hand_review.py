"""Offline checks of the individual chest-control events."""
import unittest
from scripts import nine_hand_review as review


class HandReview(unittest.TestCase):
    def test_attribution(self):
        d = review.read(review.OUTPUT)
        self.assertEqual(d['sources'],review.sources())
        self.assertEqual(len(d['rows']),6)
        self.assertIsNone(d['continuousContact'])
        self.assertIsNone(d['physicalFit'])
        self.assertEqual((d['extraCapHits'],d['possibleContainment']),(0,0))
        self.assertEqual({(r['shape'],r['mesh']) for r in d['rows']},
                         {(s,n) for s in ('short','middle','tall') for n in (28,56)})
        self.assertEqual(d['frameRateHz'],120)
        seen = {}
        for row in d['rows']:
            shape = row['shape']
            self.assertEqual(row['events'] and [r['index'] for r in row['events']],
                             [18,27,36] if shape=='short' else [18,27])
            for r in row['events']:
                i = r['index']
                self.assertEqual((r['clip'],r['frame']),{18:('01_04',636),27:('01_02',984),36:('01_04',1764)}[i])
                self.assertTrue(12<r['frame']<r['clipFrames']-13)
                self.assertEqual(r['pastWallKg'],None if shape=='middle' else [60,120])
                self.assertEqual(r['sampledOffsets'],list(range(-12,13)))
                parts = {18:{'L forearm','L hand'},27:{'L hand','L thumb'},36:{'R forearm'}}[i]
                if i==18 and shape!='short':
                    parts.add('L thumb')
                self.assertEqual(set(r['hitOffsets']),parts)
                self.assertEqual(set(r['witness']),parts)
                self.assertEqual(r['hitOffsets'],seen.setdefault((shape,i),r['hitOffsets']))
                for part, offsets in r['hitOffsets'].items():
                    self.assertTrue({-1,0,1}.issubset(offsets))
                    self.assertTrue(part.startswith('R ' if i==36 else 'L '))
                    self.assertGreater(r['witness'][part]['insideMm'],0)
                    self.assertEqual(r['witness'][part]['edge'],i==36)
                    if i==36:
                        self.assertAlmostEqual(r['witness'][part]['insideMm'],6.22,places=2)
        self.assertEqual(len(seen),7)
        self.assertEqual(seen['short',36]['R forearm'],list(range(-12,4)))
