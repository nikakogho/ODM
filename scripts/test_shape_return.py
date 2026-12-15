"""Check the virtual round trips against independent ascents and each other."""
import unittest

from scripts import shape_return as study

read,shapes = study.read,study.shapes


class ShapeReturn(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reports = {120:read(study.OUTPUT),60:read('project/shape-return-light.json')}
        cls.cases = [r for doc in cls.reports.values() for r in doc['runs']]
        cls.ascents = {(r['kg'],r['profile'],r['dt']):r for r in read(shapes.OUTPUT)['runs']}

    def test_inputs(self):
        pin = study.sources()
        for kg,doc in self.reports.items():
            self.assertEqual(doc['sources'],pin)
            self.assertEqual(len(doc['runs']),8)
            self.assertEqual({(r['kg'],r['profile'],r['dt'],r['method']) for r in doc['runs']},
                {(kg,p,dt,m) for p in ('short','tall') for dt in shapes.climb.timed.STEPS
                 for m in ('sample','second')})

    def test_approach(self):
        for r in self.cases:
            a = self.ascents[r['kg'],r['profile'],r['dt']]
            self.assertEqual((r['gearKg'],r['mu'],r['prefixChecked']),(30,.3,481))
            self.assertEqual(len(r['trace'][:121]),121)
            for x,y in zip(r['trace'][:121],a['trace'][::4],strict=True):
                self.assertEqual(x,{k:y[k] for k in x})
            self.assertEqual(r['top']['packJ'],a['packJ'])
            self.assertEqual(r['top']['floorWorkJ'],a['floorWorkJ'])
            self.assertLess(r['stats']['maxDriveErrorJ'],1e-7)
            self.assertLess(r['stats']['maxResidualJ'],.005)

    def test_release_and_clearance(self):
        for r in list(self.ascents.values())+read(shapes.prior.OUTPUT)['runs']:
            release = next(t['s'] for t in r['events'] if t['mode']=='free')
            pause = r['trace'][60]
            self.assertEqual(pause['s'],1.5)
            if (r['kg'],r['profile'])==(60,'short'):
                self.assertTrue(.876<release<.879)
                self.assertTrue(.02<pause['gapMm']<.022)
                self.assertEqual(pause['loadN'],0)
            else:
                self.assertGreater(release,1.5)
                self.assertGreater(pause['loadN'],100)
            self.assertAlmostEqual(next(t['s'] for t in r['trace'] if t['gapMm']>=5),2.025)

    def test_paired_returns(self):
        for kg,p,dt in self.ascents:
            a,b = sorted([r for r in self.cases if (r['kg'],r['profile'],r['dt'])==(kg,p,dt)],
                         key=lambda r:r['method'])
            self.assertEqual(a['method'],'sample')
            self.assertEqual(b['method'],'second')
            self.assertEqual(len(a['trace'][:229]),229)
            self.assertEqual(a['trace'][:229],b['trace'][:229])
            self.assertEqual(a['firstTouch'],b['firstTouch'])
            self.assertLess(a['firstTouch']['s'],22)
            self.assertEqual(a['samples'],b['samples'][:1])
            self.assertEqual([x['s'] for x in b['samples']],[22,22.8])
            self.assertEqual(a['observation']['impulseNs'],b['observation']['impulseNs'])
            self.assertEqual(a['observation']['freeAfterWindowS'],b['observation']['freeAfterWindowS'])
            change = b['pause']['maxLoadErrorN']-a['pause']['maxLoadErrorN']
            if (kg,p)==(60,'short'):
                self.assertTrue(.08<change<.09)
            else:
                self.assertLess(change,0)
            if kg==60:
                self.assertEqual(b['observation']['freeAfterWindowS'],0)
                self.assertLess(b['pause']['maxLoadErrorN'],1.5)
            for x in b['samples']:
                row = b['trace'][round(10*x['s'])]
                self.assertEqual((x['pullN'],x['loadN']),(row['pullN'],row['loadN']))

    def test_pause(self):
        for r in self.cases:
            self.assertEqual((r['end'],r['stop']),(24,None))
            self.assertEqual(r['pause']['count'],round(1/r['dt'])+1)
            error = max(abs(r['stats'][k]-r['initialLoadN']) for k in ('minHoldLoadN','maxHoldLoadN'))
            self.assertAlmostEqual(error,r['pause']['maxLoadErrorN'])
            self.assertGreaterEqual(error,abs(r['trace'][-1]['loadN']-r['initialLoadN']))
            self.assertGreater(r['pause']['minWallN'],0)
            if r['kg']==120:
                self.assertTrue(.055<=r['observation']['freeAfterWindowS']<=.057)
                self.assertLess(r['observation']['maxGapAfterWindowMm'],.009)
                self.assertTrue(110<r['trace'][-1]['wallN']<124)
                if r['method']=='second':
                    self.assertLess(error,2.16)
                    self.assertTrue(.999<r['trace'][-1]['loadN']/r['initialLoadN']<1)
                elif r['profile']=='tall':
                    self.assertTrue(378<error<380)
                else:
                    self.assertTrue(112<error<113)
