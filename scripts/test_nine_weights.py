"""Keep spare masses separate from shipping and audit all nine layouts."""
import unittest
from copy import deepcopy
from scripts import nine_weights as w


class WeightStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = w.read(w.OUTPUT)
        cls.rows = cls.result['scenarios']
        cls.ledger,_,prior,cls.spec,_ = map(w.read,w.FILES)
        cls.prior = prior['examples'][0]

    def test_reproducible(self):
        self.assertEqual(self.result,w.report())
        self.assertIsNone(self.result['installedPairKg'])
        self.assertIsNone(self.result['matchedConfiguration'])
        self.assertIsNone(self.result['priceChangeUsd'])
        self.assertEqual(self.result['excludedShippingG'],
                         {'BFK458-10N':5000,'BFK458-12N':6000,'BFK458-14N':7000})
        self.assertEqual(self.result['shippingPairKg'],12)
        self.assertEqual(set(self.rows),{'maker','technical'})
        self.assertEqual([row['pairKg'] for row in self.rows['technical']],[8.46,8.56])

    def test_fields(self):
        combos = self.result['combinations']
        self.assertEqual(len({(x['voltage'],x['boreMm']) for x in combos}),8)
        for row in combos:
            self.assertEqual(row['technicalPairG'],2*(3900+230+(150 if row['boreMm']==20 else 100)))
            self.assertEqual(row['headerPairG'],9000 if row['voltage']==103 else 9800)
            self.assertEqual(row['deltaCentsEur'],1 if row['boreMm']==20 else -499)
        # Changing a shipping field cannot change the technical weight sum.
        changed = deepcopy(self.spec)
        changed['rotor']['headerG'] += 700
        new,_ = w.variants(changed,self.prior)
        for a,b in zip(combos,new,strict=True):
            self.assertEqual(a['technicalPairG'],b['technicalPairG'])
            self.assertNotEqual(a['headerPairG'],b['headerPairG'])
        changed['set']['shippingLabel'] = 'Weight'
        with self.assertRaises(ValueError):
            w.variants(changed,self.prior)

    def test_all_drawings(self):
        self.assertEqual(len(self.result['limits']),9)
        for frame,limit in zip(self.ledger['frames'],self.result['limits'],strict=True):
            self.assertAlmostEqual(limit['upperKg'],frame['upperKg']-(19.3-7))
            self.assertAlmostEqual(limit['bareKg'],30-12.3-4.1-.8-frame['frameKg'])
            self.assertAlmostEqual(limit['referenceKg'],limit['bareKg']-1.725)
        self.assertAlmostEqual(self.result['savingStrictlyUnderKg'],2.5-3*.45359237+.04)
        ref, = self.rows['maker']
        self.assertGreater(ref['withReferenceLeftKg'][0],.58)
        for row in self.rows['technical']:
            self.assertLess(row['upperLeftStrictlyUnderKg'][1],-.077)
            self.assertLess(row['withReferenceLeftKg'][1],-.87)
            self.assertGreater(row['beforeHarnessLeftKg'][0],.74)
            self.assertLess(row['beforeHarnessLeftKg'][1],.86)
