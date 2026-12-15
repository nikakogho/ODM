"""Numerical consistency, causal measurement timing and complete hold checks."""
import unittest
from scripts import nine_recovery as study


class Stance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.static = study.b.read(study.balance.OUTPUT)
        cls.motion = study.b.read(study.OUTPUT)

    def test_equilibria(self):
        self.assertEqual(self.motion['sources'],study.sources())
        self.assertEqual(len(self.static['rows']),8)
        self.assertIsNone(self.static['stability'])
        self.assertIsNone(self.static['exhaustive'])
        for r in self.static['rows']:
            self.assertEqual(r['finalPivot'],'front')
            self.assertEqual(r['tensionN'],40.)
            self.assertTrue(.9<r['differenceMm']<1.9)
            self.assertGreater(r['share'],.999)
            self.assertCountEqual([q['rowsLoaded'] for q in r['roots']],[0,1])
            self.assertEqual(study.s.select(r['roots']),r['roots'][r['selected']])
            for q,a in zip(r['roots'],r['audit'],strict=True):
                self.assertGreater(a['frictionRoomN'],0)
                self.assertGreater(a['jointRoomRad'],0)
                self.assertLess(a['wallUse'],1)
                self.assertLess(max(a['linear'],a['angular'],a['forceErrorN']),1e-6)
                self.assertEqual(q['reasons'],[] if q['rowsLoaded'] else ['off wall'])

    def test_approach(self):
        self.assertEqual(len(self.motion['pairs']),4)
        self.assertIsNone(self.motion['sensorVerified'])
        self.assertIsNone(self.motion['fullRange'])
        for pair in self.motion['pairs']:
            self.assertEqual([row['dt'] for row in pair['runs']],[.0005,.00025])
            for row in pair['runs']:
                contact,obs = row['reaction'],row['observation']
                self.assertEqual(obs['pivot'],'front')
                self.assertGreater(contact['frontN'],0.)
                self.assertEqual(contact['mode'],'stick')
                self.assertEqual(row['single']['prefixHash'],row['measured']['prefixHash'])
                self.assertNotEqual(row['single']['traceHash'],row['measured']['traceHash'])
                self.assertNotEqual(obs['estimateMm'],row['singleTargetMm'])

    def test_hold(self):
        for pair in self.motion['pairs']:
            for row in pair['runs']:
                self.assertLess(row['previous'],.34)
                for key in ('single','measured'):
                    r = row[key]
                    self.assertIsNone(r['stop'])
                    self.assertEqual(r['endS'],24)
                    t = r['load']
                    self.assertEqual(t['pause']['count'],1+round(1/row['dt']))
                    self.assertAlmostEqual(t['endFraction'],t['endN']/t['initialN'])
                    self.assertAlmostEqual(t['errorN'],t['pause']['maxLoadErrorN'])
                    self.assertEqual(t['curve'][-1],[24000,round(t['endN'],3)])
                better = row['measured']['load']
                self.assertGreater(better['endFraction'],.99)
                self.assertLess(better['errorN'],row['previousErrorN'])
                self.assertLess(better['errorN'],row['single']['load']['errorN'])
                self.assertGreater(better['endWallN'],0.)
                self.assertGreater(better['gap']['lateMs'],30.)
