"""Verify the two scopes and their controls from the public summaries."""
import unittest

from scripts import fixed_bends as compare

READ = compare.READ


class Registration(unittest.TestCase):
    def test_clock(self):
        d = READ(compare.prior.OUTPUT)
        self.assertEqual(d['sources'],compare.prior.sources())
        for n,cases in d['cases'].items():
            for kg,c in cases.items():
                old = c['previous']
                self.assertEqual(old['hits'],22 if kg=='60' else 31)
                self.assertEqual(old['hits'],old['probes'][0]['total'])
                self.assertEqual(old['clipFrames'][0],['01_04',21*121])
                self.assertEqual(old['byModel'][1],0)
                self.assertTrue(all(v>99 for v in old['leftOffsetMm']))
                for count in old['aligned'].values():
                    self.assertEqual(count,old['armComparisons'])
                p = c['matched']
                self.assertEqual(p['hits'],43 if kg=='60' else 56)
                self.assertEqual(p['hits'],old['hits']+p['added'])
                self.assertEqual(p['removed']+p['lost']+p['lostHits'],0)
                self.assertEqual(p['segments'],[0,p['hits'],0])
                self.assertEqual(old['scenes'],p['retained'])
                local = c['local']
                self.assertEqual(local['scenes'],local['frames']*13)
                self.assertEqual(local['onOld'],p['hits'])
                self.assertEqual(local['profiles'],13)
                self.assertGreater(local['unanimous'],400)
                self.assertEqual(local['probes'][0]['total'],local['hits'])
                self.assertEqual(local['atOldFrames'],[13]*len(old['clipFrames']))
                for group in [old,local]:
                    hits = [x['total'] for x in group['probes']]
                    self.assertEqual(hits,sorted(hits))

    def test_fixed(self):
        d = READ(compare.OUTPUT)
        self.assertEqual(d['sources'],compare.sources())
        for kg,c in d['cases'].items():
            self.assertEqual(c['scenes'],100984)
            self.assertEqual(c['frames'],7768)
            self.assertEqual(len(c['rows']),12)
            best = min(r['hits'] for r in c['rows'])
            self.assertEqual(c['rows'][c['best']]['hits'],best)
            self.assertLessEqual(c['byShape'],best)
            self.assertLessEqual(c['byFrame'],c['byShape'])
            self.assertLessEqual(c['everyLast'],c['byFrame'])
            for row,setting in zip(c['rows'],compare.b.OPTIONS,strict=True):
                self.assertEqual({k:row[k] for k in setting},setting)
                self.assertEqual(row['hits'],sum(row['clips'].values()))
                self.assertLessEqual(row['hits'],sum(row['segments']))
                self.assertGreaterEqual(row['hits'],max(row['segments']))
