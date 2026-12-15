"""Check the matched mass-only comparison and independent price arithmetic."""
import unittest

from scripts import fit_budget as cost, mass_trip as study

read = study.read


def key(r):
    return r['kg'],r['profile'],r['dt']


class MassTrip(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = read(study.OUTPUT)
        cls.all = cls.doc['cases']
        cls.common = {key(c['trip']):c['trip'] for c in read(study.prior.OUTPUT)['cases']}
        cls.individual = {key(r):r for p in (study.landing.OUTPUT,'project/shape-return-light.json')
                          for r in read(p)['runs'] if r['method']=='second'}

    def test_inputs(self):
        self.assertEqual(self.doc['sources'],study.sources())
        self.assertEqual(len(self.all),8)
        self.assertEqual({key(c['trip']) for c in self.all},set(self.common))
        self.assertEqual(set(self.individual),set(self.common))
        for c in self.all:
            r,a = c['trip'],c['ascent']
            self.assertEqual(key(a),key(r))
            self.assertEqual(c['referenceMm'],study.reference(r['kg']))
            self.assertAlmostEqual(a['trace'][60]['requestMm'],c['referenceMm'])
            self.assertEqual(a['trace'][0]['loadN'],self.common[key(r)]['initialLoadN'])
            self.assertEqual(r['trace'][0],self.individual[key(r)]['trace'][0])
            self.assertEqual((r['gearKg'],r['mu'],r['method']),(30,.3,'second'))
            self.assertEqual((r['prefixChecked'],r['top']['packJ']),(481,a['packJ']))
            self.assertEqual((r['stop'],r['end'],r['pause']['count']),(None,24,round(1/r['dt'])+1))
            self.assertEqual([s['s'] for s in r['samples']],[22,22.8])
            self.assertLess(r['stats']['maxResidualJ'],.003)
            self.assertLess(r['stats']['maxDriveErrorJ'],1e-8)

    def test_landing(self):
        for c in self.all:
            r = c['trip']
            v = r['observation']
            k = key(r)
            self.assertEqual(v['windowS'],.05)
            self.assertEqual(v['impulseNs']<self.common[k]['observation']['impulseNs'],r['kg']==120)
            self.assertEqual(v['impulseNs']<self.individual[k]['observation']['impulseNs'],
                             r['profile']=='short')
            self.assertEqual(r['firstTouch']['s']>22,k[:2]==(120,'short'))
            self.assertEqual(v['freeAfterWindowS'],0)
            events = r['events']
            air = sum(b['s']-a['s'] for a,b in zip(events,events[1:])
                      if a['s']>12 and a['mode']=='free')
            self.assertLess(air,.00176)
            self.assertLess(r['pause']['maxLoadErrorN'],2.07)
            self.assertTrue(76<r['trace'][-1]['wallN']<124)
            self.assertGreater(r['trace'][-1]['loadN']/r['initialLoadN'],.998)


class FitBudget(unittest.TestCase):
    def test_ledger(self):
        doc = read(cost.OUTPUT)
        self.assertEqual(doc,cost.report())
        self.assertEqual((doc['paidUsd'],doc['comparisonUsd']),(416.29,2000))
        for k in ['completeNewUsd','completeProjectUsd','installedKg','fitVerified']:
            self.assertIsNone(doc[k])
        rows = doc['rows']
        self.assertEqual(len(rows),18)
        for row in rows:
            self.assertEqual(row['count'],len(row['sizes']))
            self.assertEqual(row['outside'],{'EXPERT':[1395,403,11],'AVAO':[1346,403,403]}
                             [row['family']][row['count']-1])
            self.assertAlmostEqual(row['listedNewUsd']+doc['paidUsd'],row['listedWithPaidUsd'])
            self.assertAlmostEqual(row['listedWithPaidUsd']+299.72,row['withHoldingPaidUsd'])
            self.assertAlmostEqual(row['roomUsd']+358.34,row['beforeDriveAndStopUsd'])
            self.assertAlmostEqual(row['holdingRoomUsd']+358.34,row['beforeDriveWithHoldingUsd'])
            if row['count']>=2:
                self.assertLess(row['beforeDriveWithHoldingUsd'],0)
            if row['count']==3:
                self.assertLess(row['beforeDriveAndStopUsd'],0)
        self.assertEqual(max(r['beforeDriveWithHoldingUsd'] for r in rows if r['count']==2),-138.94)
        self.assertEqual(max(r['beforeDriveAndStopUsd'] for r in rows if r['count']==3),-159.21)
        self.assertEqual(min(r['listedWithPaidUsd'] for r in rows if r['count']==2),2197.56)
