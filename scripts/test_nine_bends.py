"""Check matched samples and screen rankings independently of the dashboard."""
import unittest
from scripts import nine_bend_trade as trade

replay,b = trade.replay,trade.b
screen = replay.screen
lower = screen.prior


class Bends(unittest.TestCase):
    def test_locations(self):
        x = b.read(lower.OUTPUT)
        self.assertEqual(x['sources'],lower.sources())
        self.assertEqual(len(x['rows']),9)
        self.assertIsNone(x['physicalClearance'])
        for clip in x['summary'].values():
            for mode in clip.values():
                self.assertEqual(mode['sample']['endpoints'],0)
                for span in mode['sample']['paths'].values():
                    if span['positions']:
                        self.assertTrue(0<span['start']<span['end']<1)
        sample = x['summary']['second']['both']['common']
        self.assertEqual(sample['allLayouts'],391)
        self.assertEqual([sample['paths'][k]['positions'] for k in lower.PATHS],[2,377,387])
        self.assertEqual(set(sample['parts']),{'R hand','R thumb','L forearm'})

    def test_grid(self):
        x = b.read(screen.OUTPUT)
        self.assertEqual(x['sources'],screen.sources())
        self.assertEqual(len(x['options']),60)
        self.assertEqual(len({tuple(r['via']) for r in x['options']}),60)
        self.assertEqual(x['options'][0]['combined'],[207,132,247,403])
        self.assertIsNone(x['balanced'])
        short = x['options'][x['selected']]
        self.assertLess(short['maxChangeMm'],0)
        self.assertEqual(short['peak'],min(r['peak'] for r in x['options'] if r['maxChangeMm']<=0))
        self.assertEqual(short['peak'],182)
        self.assertEqual(min(r['peak'] for r in x['options']),130)

    def test_rebalance(self):
        for module,via in [(replay,[720,-150,170]),(trade,[720,-150,50])]:
            data = b.read(module.OUTPUT)
            self.assertEqual(data['sources'],module.sources())
            self.assertEqual(data['via'],via)
            self.assertIsNone(data['physicalFit'])
            self.assertEqual(data['gearKg'],30)
            self.assertEqual(replay.summarize(data['results']),data['totals'])
            self.assertEqual({(r['shape'],r['kg']) for r in data['results']},
                             {(s,kg) for s in ('short','middle','tall') for kg in (60,90,120)})
            for row in data['results']:
                geom = row['geometry']
                self.assertAlmostEqual(geom['roomKg']+geom['frameKg'],3.69)
                self.assertGreater(geom['heelMm'],0)
                self.assertFalse(geom['boxHits'])
            for label,clip in data['totals'].items():
                for mode,v in clip.items():
                    self.assertEqual(v['includingWall'],v['blocked']+v['wall'])
                    self.assertLessEqual(v['wallOldBlocked'],v['wall'])
                    self.assertLessEqual(v['cleanWall'],v['wall'])
                    self.assertLessEqual(v['clean'],v['blocked'])
                    self.assertEqual(v['before']+v['added']-v['removed'],v['blocked']+v['wallOldBlocked'])
