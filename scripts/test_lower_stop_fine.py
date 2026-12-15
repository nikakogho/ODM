"""Validate the step check without inferring unobserved post-fault motion."""
import unittest

from scripts import lower_stop_fine as study


class FineStop(unittest.TestCase):
    def test_observed_comparison(self):
        d = study.read(study.OUTPUT)
        self.assertTrue(d['gridAgreement'])
        self.assertAlmostEqual(d['row']['dropMm'],96.02,places=2)
        self.assertAlmostEqual(d['row']['changes']['dropMm'],17.67,places=2)
        self.assertAlmostEqual(d['pair']['dropDifferenceMm'],.09,places=2)
        self.assertAlmostEqual(d['pair']['peak_difference_n'],.37,places=2)

    def test_step(self):
        d = study.read(study.OUTPUT)
        self.assertEqual(d['sources'],study.sources())
        self.assertEqual((d['limitNm'],d['dt']),(32,.000125))
        self.assertIsNone(d['hardwareVerified'])
        if d['timeout'] is not None:
            for k in ('row','pair','gridAgreement'):
                self.assertIsNone(d[k])
            t = d['timeout']
            self.assertIn('TimeoutError',t['failure'])
            self.assertAlmostEqual(t['lastTick']*d['dt'],t['endS'])
            self.assertGreater(t['matchedPreEvent'],0)
            self.assertIsNone(t['dropMm'])
            self.assertFalse(t['passed'])
            return
        low = study.read(study.fine.lower.OUTPUT)['intervention']
        high,pair = d['row'],d['pair']
        self.assertEqual(pair['steps'],[low['dt'],d['dt']])
        self.assertEqual(high['kg'],120)
        self.assertEqual(high['triggerS'],low['triggerS'])
        self.assertEqual(high['dt'],d['dt'])
        self.assertAlmostEqual(high['endS']-high['triggerS'],3)
        self.assertEqual(high['passed'],all(high['checks'].values()))
        self.assertAlmostEqual(pair['dropDifferenceMm'],abs(high['dropMm']-low['dropMm']))
        self.assertAlmostEqual(pair['peak_difference_n'],abs(high['peakTensionN']-low['peakTensionN']))
        self.assertAlmostEqual(pair['rise_difference_m']*1000,
                               abs((high['startMm']-high['finalDropMm'])-(low['startMm']-low['finalDropMm'])))
        self.assertEqual(pair['checks']['rise'],pair['rise_difference_m']<=.002)
        self.assertEqual(pair['checks']['peak'],pair['peak_difference_n']<=2)
        self.assertEqual(d['gridAgreement'],pair['passed'])
        self.assertEqual(pair['passed'],all(pair['checks'].values()) and high['passed'] and low['passed'])
        self.assertAlmostEqual(sum(v['workJ'] for v in high['sides'].values()),high['brakeJ'])
        for v in high['sides'].values():
            self.assertTrue(0<v['workJ']<=32*v['angleRad'])
            self.assertLess(v['maxStepErrorJ'],1e-10)
