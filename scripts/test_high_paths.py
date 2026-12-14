"""Audit the two screens and controls from the published summaries."""
import unittest

from scripts import high_paths as h


def audit_clips(data):
    """Optional independent check on the frame data returned by measure()."""
    clips = [name for name,_ in data['times']]
    for kg in ['60','120']:
        counts = {name:[0,0] for name in sorted(set(clips))}
        matched = 0
        for profile in data['result'].values():
            for name,row in zip(clips,profile[kg]['arms'],strict=True):
                counts[name][0] += all(f&1 for f in row[12:])
                counts[name][1] += all(f&6 for f in row[12:])
            for modes in profile[kg]['registered']:
                if any(f&h.WALL for row in modes for f in row):
                    continue
                matched += all(any(column) for column in list(zip(*modes,strict=True))[12:])
        print(kg,counts,matched)


class HighPaths(unittest.TestCase):
    def test_controls(self):
        data = h.READ(h.OUTPUT)
        self.assertEqual(data['sources'],h.sources())
        self.assertEqual(data['resolution'],32)
        low,high = (data['cases'][str(x)] for x in h.HEIGHTS)
        for kg,c in low.items():
            control = h.READ(h.prior.OUTPUT)['cases'][kg]
            for key in ['byFrame','byShape','everyLast','best','scenes']:
                self.assertEqual(c[key],control[key])
            self.assertEqual(c['matched'],high[kg]['matched'])
            for old,repeat,new in zip(control['rows'],c['rows'],high[kg]['rows'],strict=True):
                for key in ['hits','frames','profiles','segments']:
                    self.assertEqual(old[key],repeat[key])
                self.assertEqual(new['segments'][0],old['segments'][0])
            self.assertAlmostEqual(high[kg]['right'][1]-c['right'][1],150)

    def test_scopes(self):
        for height,cases in h.READ(h.OUTPUT)['cases'].items():
            for kg,c in cases.items():
                self.assertLess(c['matched'],c['registered'])
                self.assertLess(c['registered'],c['scenes'])
                rows = c['rows']
                self.assertEqual(len(rows),12)
                self.assertLessEqual(c['byFrame'],c['byShape'])
                self.assertLessEqual(c['byShape'],min(r['hits'] for r in rows))
                for option,r,second in zip(h.OPTIONS,rows,c['secondHits'],strict=True):
                    self.assertEqual({k:r[k] for k in option},option)
                    self.assertLessEqual(max(r['segments'][0],second),r['hits'])
                    self.assertLessEqual(r['hits'],r['segments'][0]+second)
                    self.assertLessEqual(c['matched'],r['own'])
                    self.assertLessEqual(r['unanimous'],r['complete'])
                    for key in ['body','path']:
                        self.assertLessEqual(max(r[key]),r['complete'])
                        self.assertLessEqual(r['complete'],sum(r[key]))
                    self.assertEqual(r['standing'],0)
                    self.assertEqual(r['otherPoses'],0)
                    if height=='450':
                        self.assertEqual(r['path'][2],0)
                        self.assertEqual(r['body'][3:],[0,0])
                        self.assertGreater(r['complete'],0)
                if height=='450':
                    self.assertEqual(c['everyFirst']+c['everySecond'],c['byFrame'])
                    self.assertEqual(c['both'],0)
                    self.assertEqual(c['bestFirst'],6)
                    self.assertEqual(c['bestSecond'],10)
                    self.assertEqual(c['disconnected'],min(c['secondHits'])+min(r['segments'][0] for r in rows))
                    self.assertGreater(rows[6]['complete'],rows[10]['complete'])
                    self.assertLess(rows[6]['hits'],rows[10]['hits'])
