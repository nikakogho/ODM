"""Check the full set of staggered placement exclusions and independent controls."""
import unittest

from scripts import nine_stagger as s


class Stagger(unittest.TestCase):
    def test_results(self):
        data = s.c.read(s.OUTPUT)
        self.assertEqual(data['sources'], s.sources())
        self.assertEqual(data['counts'], dict(firstPaired=1164, firstSingle=167,
                                              secondSingle=1690, reference=17))
        expected = s.c.read(s.height.OUTPUT)['channels']
        self.assertEqual(len(data['channels']), 4)
        for channel, old in zip(data['channels'], expected, strict=True):
            self.assertEqual(channel['grid'], old['grid'])
            self.assertEqual(channel['waistIndex'], old['waistIndex'])
            self.assertEqual(channel['control'], old['forbidden'])
            self.assertTrue(174 < channel['upper'] < 179)
            self.assertEqual([(v['width'],v['height']) for v in channel['checks']],
                             [(76.2,152.4),(152.4,76.2)])
            for v in channel['checks']:
                self.assertGreater(v['visited'], 0)
                self.assertEqual(v['unresolved'], 0)
                self.assertIsNone(v['survivor'])
        self.assertTrue(data['excluded'])
        self.assertFalse(data['pairAloneExcluded'])
        self.assertIsNone(data['humanFit'])
