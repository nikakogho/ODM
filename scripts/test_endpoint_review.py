"""Offline regression checks on the corrected virtual geometry."""
import unittest

from scripts import endpoint_effects as e

READ = e.READ


class Endpoints(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = READ(e.OUTPUT)

    def test_controls(self):
        self.assertEqual(self.d['sources'],e.sources())
        self.assertEqual(len(self.d['controls']),7)
        self.assertLess(max(x['wallErrorN'] for x in self.d['controls']),.001)

    def test_scenes(self):
        for kg,c in READ(e.mesh.OUTPUT)['cases'].items():
            old = READ(e.mesh.w.OUTPUT)['rear'][kg]
            self.assertEqual(c['scenes'],old['scenes'])
            for x,before in zip(c['rows'],old['rows'],strict=True):
                self.assertEqual(x['before'],before['anyModel'])
                self.assertEqual(x['before'],x['after'])
                self.assertEqual(x['added']+x['removed']+x['freeAdded']+x['freeRemoved'],0)
            self.assertEqual(c['rows'][1]['free'],0)
            self.assertGreater(c['rows'][1]['onlyLink'],6000)
            self.assertGreater(c['rows'][1]['rise'],4000)

    def test_turns(self):
        t = self.d['turns']
        self.assertEqual(set(t['matched']),set(t['moments']))
        self.assertEqual(t['matched']['reference']['n'],16)
        self.assertAlmostEqual(t['matched']['reference']['freeRatioMm']['median'],23.2452)
        self.assertAlmostEqual(t['moments']['reference']['equal']['irreducibleNmPerKn']['median'],18.70221)
        self.assertGreater(t['moments']['reference']['equal']['irreducibleNmPerKn']['min'],4)
        self.assertEqual(len(self.d['rolls']),12)
        for x in self.d['rolls']:
            if x['sign']:
                self.assertLess(x['aligned']['shared']['estimatedImpulseNms'],
                                x['aligned']['independent']['estimatedImpulseNms'])

    def test_releases(self):
        rows = self.d['releases']
        self.assertEqual(len(rows),32)
        original = [x for x in rows if not x['raised']]
        raised = [x for x in rows if x['raised']]
        self.assertEqual(sum(x['matched']['n'] for x in original),560)
        for x in original:
            self.assertEqual(x['opposing'][0],0)
            self.assertEqual(x['opposing'][2],x['matched']['n'])
        for x in raised:
            self.assertGreater(x['coast']['minNms'],0)
            self.assertGreater(x['coast']['estimatedLineNms'],0)
            self.assertLess(x['coast']['maxDiscrepancyNms'],.0021)
        self.assertEqual(sum(x['kg']==60 and x['mode']=='separate' for x in raised),4)
