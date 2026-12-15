"""Check numerical sensitivity, including missing and conflicting solutions."""
import unittest

from scripts import nine_bias as study


class Bias(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = study.b.read(study.OUTPUT)

    def test_conservative_selection(self):
        assess = study.sweep.assess
        root = dict(mode='rear',rows=1,paidMm=1.,tiltDeg=-.01,reasons=[])
        for left,right,state in (([],[],'missing'),([root],[],'unresolved'),
                ([root]*2,[root]*2,'ambiguous'),([root],[dict(root,rows=2)],'unresolved')):
            check = assess(left,right)
            self.assertEqual(check['state'],state)
            self.assertIsNone(check['selected'])

    def test_modes(self):
        self.assertEqual(self.result['sources'],study.sources())
        self.assertIsNone(self.result['sensorAccuracyMm'])
        self.assertIsNone(self.result['validatedRange'])
        self.assertEqual(len(self.result['rows']),8)
        for row in self.result['rows']:
            grid = row['samples']
            self.assertEqual(tuple(x['biasMm'] for x in grid),study.sweep.GRID)
            lower,rear,upper = {(60,'original'):(-4,-.5,14),(60,'near'):(-3,1,16),
                                (120,'original'):(-3.5,1,6),(120,'earlier'):(-2.5,2,8.5)
                               }[row['kg'],row['variant']]
            for sample in grid:
                x = sample['biasMm']
                if lower<=x<=upper:
                    self.assertEqual(sample['state'],'flat' if x<rear else 'rear')
                    self.assertFalse(sample['roots'][sample['selected']]['reasons'])
                else:
                    self.assertEqual(sample['state'],'missing')
                    self.assertIsNone(sample['selected'])
                    self.assertEqual([r['reasons'] for r in sample['roots']],
                                     [['off wall']]*2 if x<lower else [])

    def test_matched_readings(self):
        runs = []
        for row in self.result['rows']:
            if (row['kg'],row['variant']) not in study.cases.CASES:
                self.assertIsNone(row['motion'])
                continue
            series = row['motion']
            runs.append((row['kg'],row['dt']))
            self.assertEqual([s['biasMm'] for s in series],[-2,0,2])
            self.assertEqual(len({s['motion']['prefixHash'] for s in series}),1)
            self.assertEqual(len({s['motion']['traceHash'] for s in series}),3)
            self.assertEqual(study.static_record(row,-2)['mode'],'flat')
            self.assertEqual(study.static_record(row,2)['mode'],'rear')
            for r in series:
                self.assertAlmostEqual(r['deltaMm'],study.static_record(row,r['biasMm'])['paidMm']
                                       -study.static_record(row,0)['paidMm'],places=7)
                self.assertEqual(r['rawHash'] is None,r['biasMm']==0)
        self.assertCountEqual(runs,[(kg,dt) for kg in (60,120) for dt in (.0005,.00025)])

    def test_failures_and_hold(self):
        from math import pi,exp
        cfg,*_ = study.f.geometry((120,'short',.00025,1.9))
        d = cfg['drive']
        minimum = d['tail_tension_n']/exp(d['capstan_mu']*2*pi*d['capstan_wraps'])
        for row in self.result['rows']:
            for item in row['motion'] or []:
                m = item['motion']
                if row['kg']==120 and item['biasMm']==-2:
                    self.assertEqual(m['stop'],'traction or line force')
                    self.assertTrue(22.8<m['endS']<23.)
                    self.assertLess(m['last']['pullN'],minimum)
                    self.assertEqual(m['last']['s'],m['endS'])
                    self.assertIsNone(m['load'])
                    continue
                self.assertIsNone(m['stop'])
                self.assertEqual(m['endS'],24.)
                load = m['load']
                self.assertEqual(load['pause']['count'],1+round(1/row['dt']))
                self.assertGreater(load['gap']['totalMs'],0)
                self.assertTrue(load['minFraction']<=load['endFraction']<=load['maxFraction'])
                if item['biasMm']==0:
                    self.assertAlmostEqual(load['endFraction'],1.,delta=.001)
                elif row['kg']==120:
                    self.assertTrue(.87<load['endFraction']<.88)
                else:
                    self.assertTrue(1.<load['endFraction']<1.04)
