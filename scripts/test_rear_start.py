"""Offline checks against the committed unoccupied startup comparison."""
import unittest

from scripts import rear_start as s


class RearStart(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = s.READ(s.OUTPUT)
        cls.rows = cls.result['rows']

    def test_scope(self):
        self.assertEqual(self.result['sources'],s.sources())
        self.assertCountEqual([(x['kg'],x['riseMm'],x['rearMm'],x['settleMs']) for x in self.rows],
                              [(kg,*case) for kg in (60,120) for case in s.GRID])

    def test_history(self):
        for x in self.rows:
            self.assertAlmostEqual(x['weightN'],(x['kg']+40)*9.80665)
            self.assertEqual(x['sampleCount'],201)
            self.assertEqual([round(p['s']*5) for p in x['history']],list(range(21)))
            self.assertEqual(x['ready'],all(x['gates'].values()))
            self.assertEqual(x['ready'],x['rearMm']==0)
            if x['ready']:
                self.assertEqual(x['zeroSamples'],0)
                self.assertGreater(min(x['loads']),0)
                self.assertLess(x['wrenchError'],1e-7)
                self.assertEqual(x['startFault'],'NONE')
                self.assertEqual(x['static']['excessNm'],0)
                if x['riseMm']==0:
                    self.assertAlmostEqual(sum(x['loads']),x['static']['normalN'],delta=.001)
            else:
                self.assertNotIn('startHash',x)
                self.assertFalse(x['gates']['angular_speed'])
                self.assertGreater(x['static']['excessNm'],0)
                self.assertGreater(x['zeroSamples'],0)

    def test_repeat(self):
        for kg,n in [(60,6),(120,8)]:
            coarse,fine = [x for x in self.rows if x['kg']==kg and x['rearMm']==x['riseMm']==300]
            self.assertEqual(coarse['gates'],fine['gates'])
            for x in [coarse,fine]:
                self.assertEqual(x['zeroSamples'],n)
                self.assertGreater(x['spin'],.4)
                self.assertGreater(x['speed'],.005)
            self.assertAlmostEqual(coarse['spin'],fine['spin'],delta=.001)

    def test_required_height(self):
        for kg,c in self.result['limits'].items():
            self.assertTrue(0<c['limitMm']<100)
            for x in c['endOffsetMm']:
                self.assertAlmostEqual(x,100)
            self.assertEqual(c['heightM'],.6)
            for x in c['cases']:
                self.assertAlmostEqual(x['pitchNm'],x['needM']*x['normalN'])
                self.assertEqual(x['excessNm']>0,x['rearMm']>c['limitMm'])
                self.assertTrue(x['hits'] or x['excessNm']>0)
            # Recover the pitch moment independently from the original frame
            # using the line slope on each side.
            base, = [x for x in self.rows if str(x['kg'])==kg and x['riseMm']==x['rearMm']==0]
            for eye,end in zip(base['eyeM'],c['ends'],strict=True):
                y,z = (eye[j]-base['comM'][j] for j in [1,2])
                expected = y-z*(end[1]-eye[1])/(end[2]-eye[2])
                self.assertAlmostEqual(expected,base['static']['needM'])
            self.assertAlmostEqual(c['cases'][-1]['needM'],1.56085 if kg=='60' else 1.60699,places=5)
