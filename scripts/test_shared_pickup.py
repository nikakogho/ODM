"""Evidence checks for the virtual transfer comparisons."""
import unittest

from scripts import shared_pickup as shared, smooth_pickup as smooth, pause_pickup as pause
from scripts import shared_trip as full

climb,read = shared.climb,shared.read


def release(r):
    return next(x['s'] for x in r['events'] if x['mode']=='free')


class Pickup(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reports = [read(m.OUTPUT) for m in (shared,smooth,pause)]
        cls.rows = [x['runs'] for x in cls.reports]
        cls.mm = cls.reports[0]['referenceMm']

    def test_controls(self):
        self.assertAlmostEqual(self.mm,2.3493262187641584)
        self.assertEqual(shared.reference_mm(),self.mm)
        for module,doc in zip((shared,smooth,pause),self.reports,strict=True):
            self.assertEqual(doc['sources'],module.sources())
            self.assertEqual(len(doc['runs']),12)
            self.assertEqual({(r['kg'],r['profile'],r['dt']) for r in doc['runs']},
                {(kg,p,dt) for kg in (60,120) for p in ('short','middle','tall')
                 for dt in climb.timed.STEPS})

    def test_requests(self):
        for old,a,b,c in zip(shared.controls(),*self.rows,strict=True):
            for r in (a,b,c):
                self.assertEqual((r['kg'],r['profile'],r['dt'],r['mu'],r['gearKg']),
                                 (old['kg'],old['profile'],old['dt'],.3,30))
                self.assertEqual(r['trace'][0],old['trace'][0])
                self.assertEqual((r['end'],r['stop'],len(r['trace'])),(3,None,121))
                self.assertAlmostEqual(r['trace'][-1]['requestMm'],self.mm+10)
                self.assertGreater(min(x['gapMm'] for x in r['trace'][100:]),9.53)
                self.assertGreater(r['stats']['minWeakShareFree'],.24)
                self.assertLess(r['stats']['maxResidualJ'],.002)
                self.assertLess(r['stats']['maxDriveErrorJ'],1e-8)
                self.assertAlmostEqual(r['packJ'],r['packLossJ']+r['driveLossJ']+
                                       r['rotorJ']+r['differentialWorkJ'])
            self.assertAlmostEqual(a['trace'][60]['requestMm'],self.mm)
            self.assertEqual(a['trace'][40]['requestMm'],a['trace'][60]['requestMm'])
            for x in b['trace']:
                value = smooth.smooth(x['s'],3.,self.mm)[0]
                self.assertAlmostEqual(x['requestMm'],1000*(3.-value))
            for i,x in enumerate(c['trace']):
                j = max(0,i-20) if i<60 else i
                self.assertAlmostEqual(x['requestMm'],a['trace'][j]['requestMm'])

    def test_effects(self):
        for a,b,c in zip(*self.rows,strict=True):
            self.assertLess(b['stats']['maxSpeed'],a['stats']['maxSpeed']/2)
            self.assertLess(b['stats']['maxTrackMm'],.059)
            self.assertLess(abs(c['stats']['maxPullN']-a['stats']['maxPullN']),.5)
            self.assertLess(abs(c['differentialWorkJ']-a['differentialWorkJ']),.004)
            if a['kg']==60:
                self.assertEqual(a['trace'][60]['loadN'],0)
                self.assertTrue(.62<release(a)<.66)
                self.assertTrue(13<b['packJ']-a['packJ']<14)
                self.assertTrue(9<a['packJ']-c['packJ']<10)
            else:
                self.assertTrue(345<a['trace'][60]['loadN']<389)
                self.assertTrue(1.7<release(a)<1.72)
                self.assertTrue(66<b['packJ']-a['packJ']<71)
                self.assertTrue(15<a['packJ']-c['packJ']<17)
            self.assertTrue(.69<release(b)<.88)


class Trip(unittest.TestCase):
    def test_round_trip(self):
        doc = read(full.OUTPUT)
        self.assertEqual(doc['sources'],full.sources())
        cases = doc['cases']
        self.assertEqual(len(cases),8)
        refs = {(r['kg'],r['profile'],r['dt']):r for r in read(shared.OUTPUT)['runs']
                if r['profile']!='middle'}
        for case in cases:
            a,r = case['ascent'],case['trip']
            ref = refs.pop((a['kg'],a['profile'],a['dt']))
            self.assertEqual(a['trace'][:121],ref['trace'])
            self.assertEqual((a['end'],a['stop'],len(a['trace'])),(12,None,481))
            self.assertEqual((r['end'],r['stop'],r['pause']['count']),
                             (24,None,round(1/r['dt'])+1))
            self.assertEqual([x['s'] for x in r['samples']],[22,22.8])
            self.assertEqual(r['prefixChecked'],481)
            self.assertTrue(505<a['trace'][-1]['riseMm']<508)
            self.assertTrue(.99<r['trace'][-1]['loadN']/r['initialLoadN']<1)
            self.assertGreater(r['trace'][-1]['wallN'],76)
            self.assertFalse(any(e['s']>12 and e['mode']=='free' for e in r['events']))
            self.assertEqual(r['observation']['freeAfterWindowS'],0)
            self.assertEqual(r['observation']['windowS'],.05)
            old = read('project/shape-return-light.json' if r['kg']==60 else full.landing.OUTPUT)
            prev, = [v for v in old['runs'] if v['dt']==r['dt'] and v['profile']==r['profile']
                     and v['method']=='second']
            ratio = r['observation']['impulseNs']/prev['observation']['impulseNs']
            if r['kg']==120:
                self.assertGreater(ratio,3)
                self.assertLess(ratio,4.1)
                self.assertTrue(21.29<r['firstTouch']['s']<21.33)
                self.assertGreater(prev['observation']['freeAfterWindowS'],.05)
            else:
                self.assertLess(ratio,1)
                self.assertTrue(22.54<r['firstTouch']['s']<22.56)
                self.assertEqual(r['samples'][0]['loadN'],0)
                self.assertGreater(r['pause']['maxLoadErrorN'],prev['pause']['maxLoadErrorN'])
            self.assertEqual(r['top']['packJ'],a['packJ'])
            self.assertEqual((r['kg'],r['profile'],r['dt']),(a['kg'],a['profile'],a['dt']))
            self.assertEqual((r['gearKg'],r['method']),(30,'second'))
            self.assertLess(r['stats']['maxResidualJ'],.005)
            self.assertLess(r['stats']['maxDriveErrorJ'],1e-7)
            for x in r['samples']:
                row = r['trace'][round(10*x['s'])]
                self.assertEqual((x['pullN'],x['loadN']),(row['pullN'],row['loadN']))
        self.assertFalse(refs)
