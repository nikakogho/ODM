"""Check mass accounting and the static near-unloading comparison."""
import unittest

from scripts import layout_split as split


class LayoutSplit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = split.path.read(split.OUTPUT)

    def test_reproduce(self):
        self.assertEqual(self.data, split.report())
        self.assertIsNone(self.data['dynamicVerified'])
        self.assertIsNone(self.data['fitVerified'])

    def test_inventory(self):
        d = self.data['ledger']
        self.assertEqual((d['customKg'], d['installedKg']), (None, None))
        self.assertEqual(d['layouts'], dict(upper=4.9, worn=6.625, prior=7.01, lower=8.04066))
        self.assertAlmostEqual(d['upperBaseKg'], 2.84 + 2.5 + 2 + 2.65934 + 4.96)
        self.assertAlmostEqual(d['lowerBaseKg'], 50 * .082 + .8)
        self.assertAlmostEqual(d['lowerRoomKg'], 2.11 - 1.725)
        self.assertEqual(len(d['cases']), 7)
        for c in d['cases']:
            self.assertAlmostEqual(c['customRoomKg'], 30 - 19.85934 - c['pairKg'])
            self.assertAlmostEqual(c['wornRoomKg'], c['customRoomKg'] - 1.725)
            self.assertAlmostEqual(c['upperPackOnlyUnderKg'], c['upperRoomKg'] + 2.5 - 3*.45359237)
            self.assertAlmostEqual(c['upperLightDrivesUnderKg'], c['upperPackOnlyUnderKg'] + .04)
        ref, seller = d['cases'][:2]
        self.assertAlmostEqual(ref['wornRoomKg'], 1.41566)
        self.assertAlmostEqual(seller['wornRoomKg'], -3.58434)
        basic = next(c for c in d['cases'] if c['name'] == 'BFK457-12 Basic')
        self.assertAlmostEqual(basic['wornRoomKg'], -.98434)
        self.assertAlmostEqual(basic['upperLightDrivesUnderKg'], -.19011711)
        self.assertAlmostEqual(basic['wornLightDrivesUnderKg'], .19488289)

    def test_friction(self):
        rows = [r for r in self.data['trials'] if r['friction']]
        self.assertEqual([r['layout'] for r in rows], ['prior', 'lower'])
        for row, edges in zip(rows, (['front']*3, ['front', 'flat', 'rear']), strict=True):
            self.assertEqual((row['kg'], row['profile']), (120, 'short'))
            a, b = row['friction']
            self.assertEqual((a['steps'], b['steps']), (1000, 2000))
            self.assertEqual(a['probes'], b['probes'])
            self.assertEqual([p['edge'] for p in a['probes']], edges)
            self.assertEqual(a['netMm'], b['netMm'])
            self.assertEqual(a['probes'][-1]['floorN'], row['floor999N'])

    def test_edge_sensitivity(self):
        trials = self.data['trials']
        self.assertEqual(len(trials), 36)
        self.assertEqual(sum(r['kernelChecks'] for r in trials), 224)
        grid = {(r['kg'], r['profile'], r['layout']): r for r in trials}
        changes = []
        for r in trials:
            self.assertAlmostEqual(r['lowerGearKg'] + r['upperGearKg'], 30)
            self.assertAlmostEqual(r['floor995N'], (r['kg']+30)*9.80665*.005, places=5)
            self.assertGreater(r['floor999N'], 0)
            self.assertLess(r['floor999N'], r['floor995N'])
            self.assertGreater(r['endWeakPct'], 23)
        for kg in (60, 90, 120):
            for profile in ('short', 'middle', 'tall'):
                for layout in ('prior', 'lower', 'upper', 'worn'):
                    r = grid[kg, profile, layout]
                    if r['edge999'] != grid[kg, profile, 'prior']['edge999']:
                        changes.append((kg, profile, layout))
        self.assertEqual(changes, [(120, 'short', 'lower')])
        for key in ('edge995', 'edge999'):
            self.assertEqual(grid[120, 'short', 'prior'][key], 'front')
            self.assertEqual(grid[120, 'short', 'lower'][key], 'rear')
