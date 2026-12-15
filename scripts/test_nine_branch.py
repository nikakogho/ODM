"""A better pooled score can hide a worse result on an entire climb."""
import unittest
from scripts import nine_branch as n


class Branch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = n.b.read(n.OUTPUT)
        cls.rows = cls.data['rows']

    def test_controls_and_denominators(self):
        self.assertEqual(self.data['sources'], n.sources())
        self.assertEqual(self.data['summary'], n.summary(self.rows))
        self.assertEqual({(r['kg'],r['shape']) for r in self.rows},
                         {(kg,s) for kg in (60,90,120) for s in ('short','middle','tall')})
        for r in self.rows:
            n.verify(r['kg'],r['shape'],r['groups'])
            self.assertEqual([g['label'] for g in r['groups']], ['firstA','firstB','firstSingle','second'])
            for g in r['groups']:
                self.assertEqual(len(g['common']),len(n.BRANCHES))
                self.assertEqual(len({x['eligible'] for x in g['common']}),1)
                for partial,full in zip(g['common'],g['stats']):
                    self.assertLessEqual(partial['eligible'],full['eligible'])
                    self.assertLessEqual(partial['any'],full['any'])
                    self.assertEqual(full['occupied'],0)
        self.assertIsNone(self.data['loadedMotion'])
        self.assertIsNone(self.data['fitVerified'])

    def test_recording_reversal(self):
        def count(label,i):
            return sum(g['common'][i]['any'] for r in self.rows for g in r['groups'] if g['label']==label)
        self.assertEqual([count('second',i) for i in (0,-1)],[24,152])
        self.assertEqual([count('firstA',i)+count('firstSingle',i) for i in (0,-1)],[237,57])
        self.assertEqual([x['any'] for x in self.data['summary']],[261,573,883,719,575,396,356,607,209])
        for x in self.data['summary']:
            self.assertEqual(x['eligible'],51620)
            self.assertGreater(x['high'],0)
        for row in self.rows:
            if row['shape']=='short':
                continue
            for i in range(len(n.BRANCHES)):
                for convention in ('fixed','projected'):
                    self.assertGreater(sum(g['common'][i][convention] for g in row['groups']
                                           if g['label']!='firstB'),0)

    def test_mass_and_wall_limits(self):
        for row in self.rows:
            self.assertEqual(tuple(x['branch'] for x in row['info']),n.BRANCHES)
            for t in row['info']:
                self.assertAlmostEqual(t['frameKg']+t['roomKg'],3.69)
                self.assertGreater(t['roomKg'],0)
                self.assertGreater(t['heelMm'],0)
                self.assertFalse(t['boxHits'])
                wall = t['wall']
                self.assertLess(wall['fixedTipMm'],0)
                for k in ('startMm','projectedStartMm','midMm','projectedMidMm'):
                    self.assertGreater(wall[k],0)
        self.assertAlmostEqual(max(r['info'][-1]['wall']['maxFractionBeyond'] for r in self.rows),.25,places=3)
        self.assertLess(self.data['summary'][0]['minRearHeelMm'],0)
        self.assertGreater(self.data['summary'][-1]['minRearHeelMm'],0)
