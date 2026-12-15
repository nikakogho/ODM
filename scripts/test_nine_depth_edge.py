"""Offline heel sensitivity checks without survey rows or new motion replays."""
import unittest

from scripts import nine_depth_edge as edge


class HeelEdge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = edge.read(edge.OUTPUT)
        cls.control = edge.read(edge.stance.OUTPUT)

    def test_scope(self):
        d = self.data
        self.assertEqual(d['sources'], edge.sources())
        for key in ('seed','drawings','frames','controls','gearKg'):
            self.assertEqual(d[key], self.control[key])
        self.assertEqual((d['offsetMm'],d['drawings'],d['frames'],d['controls']), (10,64,9,25))
        self.assertLess(d['maxErrorMm'], 1e-8)
        for k in ('measuredHeel','loadedMotion','physicalFit','populationCoverage'):
            self.assertIsNone(d[k])
        self.assertEqual(d['drawnReachMm'], edge.read(edge.inputs.OUTPUT)['drawing']['heelMm'])
        self.assertEqual(d['profileReachMm'], dict(short=1563*25/640,light=1623*25/640))
        self.assertEqual(d['contrastMm'], 2.34375)
        self.assertEqual(set(d['cases']), {'nominal','allowance'})

    def test_unchanged_control_and_paired_changes(self):
        for pack, rows in self.data['cases'].items():
            self.assertEqual(set(rows), {'paired','60','120'})
            for mass, row in rows.items():
                old = self.control['cases'][pack][mass]['offsets']['10']
                self.assertEqual(row['maxSpreadMm'], old['maxSpreadMm'])
                for k in ('minMm','failAny','failAll'):
                    self.assertEqual(row['original'][k], old[k])
                self.assertEqual(row['marginMm']['min'], old['minMm'])
                for which, delta in [('rearward',-2.34375),('original',0.),('forward',2.34375)]:
                    r = row[which]
                    self.assertEqual(r['shiftMm'], delta)
                    self.assertAlmostEqual(r['minMm'], old['minMm'] - delta)
                    self.assertTrue(0 <= r['failAll'] <= r['failAny'] <= 64)
                    self.assertEqual(r['failAny'], old['failAny'] + r['newlyFail'] - r['recovered'])
                    if delta <= 0:
                        self.assertEqual(r['newlyFail'], 0)
                        self.assertLessEqual(r['failAll'], old['failAll'])
                    if delta >= 0:
                        self.assertEqual(r['recovered'], 0)
                        self.assertGreaterEqual(r['failAll'], old['failAll'])
                required = row['requiredReachMm']
                self.assertEqual((required['n'],required['missing']), (64,0))
                self.assertTrue(0 < required['min'] <= required['median'] <= required['max'])

    def test_six_comparisons(self):
        for pack, mass, counts, low, high in (
                ('nominal','paired',(0,0,1),50.255675,63.402780),
                ('nominal','60',(1,7,10),51.775401,72.673429),
                ('nominal','120',(0,0,0),43.781174,63.663777),
                ('allowance','paired',(1,2,8),53.227199,67.340615),
                ('allowance','60',(8,12,23),54.600758,76.466250),
                ('allowance','120',(0,0,1),47.001910,67.766812)):
            case = self.data['cases'][pack][mass]
            for key in ('failAny','failAll'):
                self.assertEqual(tuple(case[k][key] for k in ('rearward','original','forward')), counts)
            self.assertAlmostEqual(case['requiredReachMm']['min'],low,places=5)
            self.assertAlmostEqual(case['requiredReachMm']['max'],high,places=5)

    def test_strict_threshold_and_frame_disagreement(self):
        # Equality fails even in the least favorable frame alone. A drawing
        # can switch from failing all frames to failing just one and stay flagged.
        margins = [[-2.,-1.], [0.,1.], [2.,3.], [4.,5.]]
        r = edge.compare(margins, [60.,65.,70.,75.], 2.)
        self.assertEqual(r['requiredReachMm'], dict(n=4,missing=0,min=62.,median=66.5,max=71.))
        for name, any_fail, all_fail, gained, lost in (
                ('rearward',1,0,1,0), ('original',2,1,0,0), ('forward',3,2,0,1)):
            x = r[name]
            self.assertEqual((x['failAny'],x['failAll'],x['recovered'],x['newlyFail']),
                             (any_fail,all_fail,gained,lost))
