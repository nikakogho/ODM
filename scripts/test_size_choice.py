"""Offline checks for stock arithmetic, range membership and selection effort."""
import unittest

import numpy as np

from scripts import size_choice as s


class SecondChoice(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = s.read(s.OUTPUT)

    def test_identity_and_folds(self):
        self.assertEqual(self.d['sources'],s.sources())
        for size,v in self.d['studies'].items():
            previous = s.read(s.PREVIOUS)['folds']
            self.assertEqual(v['n'],5428)
            for x,y in zip(v['folds'],previous,strict=True):
                self.assertEqual(x['n'],y['n'])
                saved = y['sizes'][int(size)-1]
                self.assertEqual(x['missed'],saved['outsideSelected'])
                self.assertEqual(x['outsideAll'],saved['outsideAll'])
                self.assertLessEqual(x['waistOnly'],x['missed'])
                self.assertLessEqual(x['nearestRecovered'],x['anyAdjacentRecovered'])
            for k in ['n','missed','outsideAll','nearestRecovered','anyAdjacentRecovered','waistOnly']:
                self.assertEqual(sum(f[k] for f in v['folds']),v[k])
            self.assertEqual(v['missed']-v['nearestRecovered'],v['outsideAll'])
            self.assertEqual(v['waistOnly'],5)
            self.assertEqual([r['mm'] for r in v['curve']],list(range(51)))
            for r in v['curve']:
                self.assertTrue(0<=r['recovered']<=r['missesFlagged']<=r['flagged']<=v['n'])
                self.assertLessEqual(r['missesFlagged'],v['missed'])
                self.assertLessEqual(r['recovered'],v['nearestRecovered'])
            for k in ('flagged','missesFlagged','recovered'):
                self.assertTrue(np.all(np.diff([r[k] for r in v['curve']])>=0))
            full = next(r for r in v['curve'] if r['recovered']==v['nearestRecovered'])
            self.assertEqual((full['mm'],full['flagged']),(16,1867) if size=='2' else (18,3042))

    def test_boundary_tie(self):
        # A tie selects the lower group. A failed waist can still match the other group.
        train = np.array([[0,0,0],[1,1,1],[6,1,2],[9,2,1],[10,2,2]])
        test = np.array([[1,1,1],[6,1,1],[11,1,1]])
        out = s.evaluate(train,test,2,dict(outsideSelected=2,outsideAll=1))
        self.assertEqual(out['nearestRecovered'],1)
        self.assertEqual(out['flags'][0],[0,0,0])
        self.assertEqual(out['flags'][1],[3,2,1])

    def test_stock(self):
        prices = self.d['prices']
        self.assertEqual(prices,s.prices())
        self.assertEqual(len(prices['rows']),9)
        self.assertIsNone(prices['remainingUsd'])
        self.assertIsNone(prices['completeUsd'])
        stock = s.read('project/line-inventory.json')['inventory']
        for r in prices['rows']:
            initial, = [p for p in stock['rows'] if p['seller']==r['seller']]
            self.assertAlmostEqual(r['newUsd'],initial['twoStockNewUsd']+(r['count']-1)*319.99)
            self.assertAlmostEqual(r['includingPaidUsd'],416.29+r['newUsd'])
            self.assertAlmostEqual(r['roomUsd'],2000-r['includingPaidUsd'])
            self.assertEqual(r['roomUsd']<0,r['count']==3)
