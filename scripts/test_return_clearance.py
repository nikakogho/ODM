"""Verify the selected moments in each saved uninterrupted return."""
import json
import unittest

from scripts import return_clearance as study


class ReturnClearance(unittest.TestCase):
    def test_controls(self):
        result = json.loads((study.ROOT/study.OUTPUT).read_bytes())
        self.assertEqual(study.report(),result)
        self.assertIsNone(result['interruptedDropMm'])
        self.assertIsNone(result['contactOutcome'])
        self.assertEqual(result['intervalS'],.1)
        rows = result['rows']
        self.assertEqual(len(rows),14)
        self.assertEqual({(r['kg'],r['profile'],r['dt']) for r in rows},
                         {(kg,p,dt) for kg in (60,90,120) for p in ('short','middle','tall')
                          if kg!=90 or p=='middle' for dt in (.0005,.00025)})
        for r in rows:
            a,b = r['fastestEnd'],r['transition']
            self.assertEqual((a['s'],b['s']),(16,20))
            self.assertEqual((a['floorN'],b['floorN']),(0,0))
            self.assertTrue(257.5<a['gapMm']<258.2 and 10.04<b['gapMm']<10.09)
            self.assertTrue(116.17<a['downMmPerS']<116.37 and abs(b['downMmPerS'])<.1)
            self.assertTrue(445<b['pullN']<744)
            self.assertTrue(b['s']<r['firstTouchS']<22)
            self.assertEqual(r['gearKg'],30)
