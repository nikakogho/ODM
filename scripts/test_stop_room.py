"""Check component scope, cash, competing mass figures and time window arithmetic."""
import json
import unittest

from scripts import stop_room as study


def read(key):
    return json.loads((study.ROOT/'project'/(key+'.json')).read_bytes())


class StopRoom(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read('stop-room')
        cls.small,cls.large = cls.data['examples']

    def test_archive(self):
        self.assertEqual(self.data,study.report())
        for key in ('installedKg','siteKg','protectionUsd','completeNewUsd','completeProjectUsd','verifiedStop'):
            self.assertIsNone(self.data[key])

    def test_mass(self):
        d = self.data
        self.assertAlmostEqual(d['baseKg'],21.58434)
        self.assertAlmostEqual(d['baseKg'],d['upperKg']+d['lowerKg'])
        self.assertAlmostEqual(d['lowerKg'],1.725+.8+4.1)
        self.assertAlmostEqual(d['baseRoomKg'],8.41566)
        self.assertAlmostEqual(d['baseOverKg'],20.40511711)
        for e,kg in ((self.small,[7,12]),(self.large,[10.4,14])):
            for source,pair in zip(('catalogue','listing'),kg):
                r = e['weights'][source]
                self.assertEqual(r['pairKg'],pair)
                self.assertAlmostEqual(r['partialKg'],21.58434+pair)
                self.assertAlmostEqual(r['upperRoomKg']+d['lowerRoomKg'],30-r['partialKg'])
                self.assertAlmostEqual(r['roomKg'],30-r['partialKg'])
        self.assertGreater(self.small['weights']['catalogue']['roomKg'],0)
        self.assertLess(self.small['weights']['listing']['roomKg'],0)
        self.assertGreater(self.large['weights']['catalogue']['partialOverKg'],30)

    def test_price(self):
        stock = {(r['rope'],r['count']):r for r in read('technic-budget')['rows']}
        for e,price in ((self.small,872.77),(self.large,1304.83)):
            self.assertEqual(e['pairUsd'],price)
            self.assertEqual(len(e['costs']),9)
            for r in e['costs']:
                old = stock[r['rope'],r['count']]
                self.assertAlmostEqual(r['newUsd'],old['withHoldingNewUsd']-299.72+price)
                self.assertAlmostEqual(r['totalUsd'],r['newUsd']+416.29)
                self.assertAlmostEqual(r['preferredRoomUsd'],2000-r['totalUsd'])
                self.assertAlmostEqual(r['stretchRoomUsd'],3000-r['totalUsd'])
        room = {r['rope']:r['stretchRoomUsd'] for r in self.small['costs'] if r['count']==3}
        self.assertEqual(room,dict(regular=-10.31,sale=44.68,twoShort=-155.26))

    def test_work(self):
        periods = self.data['windows']
        self.assertEqual({(w['side'],w['dt']) for w in periods},
                         {(s,t) for s in ('left','right') for t in (.00025,.000125)})
        self.assertEqual([self.small['serviceNm'],self.large['serviceNm']],[32,60])
        for w,g,h in zip(periods,self.small['gapsJ'],self.large['gapsJ'],strict=True):
            self.assertAlmostEqual(w['startS'],.285)
            self.assertAlmostEqual(g,w['workJ']-32*w['angleRad'])
            self.assertAlmostEqual(h,w['workJ']-60*w['angleRad'])
            self.assertTrue(4.23<g<4.24 and -1.78<h<-1.76)
