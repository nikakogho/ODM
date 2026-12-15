"""Check shape transfer, withheld location, ambiguous estimates and support accounting."""
import unittest
from scripts import nine_expand as e

study = e.study


class TransferStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = e.b.read(e.OUTPUT)
        cls.rows = cls.data['rows']

    def test_transfer(self):
        self.assertEqual(self.data['sources'],e.sources())
        self.assertEqual(self.data['equipmentKg'],30)
        for k in ('sensorAccuracy','physicalFit','validatedRange'):
            self.assertIsNone(self.data[k])
        self.assertEqual([(x['kg'],x['shape'],x['dt']) for x in self.rows],
                         [(*pair,dt) for pair in study.PAIRS for dt in study.STEPS])
        self.assertEqual(len(self.data['calibration']),2)
        for pair,c in zip(study.PAIRS,self.data['calibration'],strict=True):
            row = c['hold']
            self.assertEqual((row['kg'],row['shape']),pair)
            self.assertTrue(row['passed'] and row['continuous'])
            self.assertGreater(row['peak']['minPointN'],0)
            for length,pull in zip(row['initial']['paidM'],row['initial']['tensionN'],strict=True):
                self.assertAlmostEqual(length,c['matchM'],places=9)
                self.assertAlmostEqual(pull,c['pullN'],places=6)
        control = self.data['control']
        ref, = [x for x in e.b.read(e.reference.OUTPUT)['rows'] if x['dt']==control['job'][2]]
        self.assertEqual(control['traceHash'],ref['results']['pitch']['motion']['traceHash'])

    def test_support(self):
        for row in self.rows:
            p,z = row['pitch'],row['exact']
            if p.get('prefixHash'):
                self.assertEqual(p['prefixHash'],z['prefixHash'])
            for motion in (p,z):
                load = motion['load']
                if motion['stop']:
                    self.assertIsNone(load)
                    continue
                self.assertEqual(motion['endS'],24)
                self.assertEqual(load['pause']['count'],1+round(1/row['dt']))
                self.assertAlmostEqual(load['endFraction'],motion['last']['loadN']/load['initialN'])
                self.assertLessEqual(load['minFraction'],load['endFraction'])
                self.assertGreaterEqual(load['maxFraction'],load['endFraction'])
                self.assertAlmostEqual(load['errorN'],load['pause']['maxLoadErrorN'])
                self.assertEqual([t for t,_ in load['curve']],list(range(22000,24001,100)))
            if 'positionErrorMm' in z:
                self.assertEqual(z['positionErrorMm'],0.)
                self.assertEqual(z['observation']['location'],z['observation']['usedM'])

    def test_result_limits(self):
        for pair in study.PAIRS:
            fine,coarse = [r for r in self.rows if (r['kg'],r['shape'])==pair]
            for row in (fine,coarse):
                p,z = row['pitch'],row['exact']
                self.assertLess(abs(p['positionErrorMm']),.021)
                self.assertGreater(p['load']['minFraction'],.998)
                self.assertGreater(z['load']['endFraction'],.9999)
                self.assertGreater(p['load']['gap']['lateMs'],35)
                self.assertEqual(p['landing']['windowS'],.05)
                self.assertEqual(p['landing']['impulseNs'],z['landing']['impulseNs'])
                self.assertTrue(505<p['stats']['maxRiseMm']<510)
            a,c = fine['pitch']['landing'],coarse['pitch']['landing']
            self.assertLess(abs(a['impulseNs']/c['impulseNs']-1),.003)
            self.assertGreater(a['peakN']/c['peakN'],1.5)

    def test_reading(self):
        for pair in study.PAIRS:
            cfg,m,*_ = study.transfer(*pair)
            obs = dict(study.inv.start(m,cfg),mode='stick')
            with self.assertRaises(study.NoEstimate):
                study.target('pitch',m,cfg,obs)
            self.assertEqual(len(study.inv.feasible(obs['roots'])),2)
            self.assertNotIn('estimateMm',obs)
            for row in self.rows:
                if (row['kg'],row['shape'])!=pair or 'positionErrorMm' not in row['pitch']:
                    continue
                p = row['pitch']
                obs = p['observation']
                # Omit the actual pivot and location and change the diagnostic floor reading.
                raw = dict(mode=obs['mode'],paidMm=obs['paidMm'],loadN=obs['loadN']+1,
                           pullN=obs['pullN'])
                study.target('pitch',m,cfg,raw)
                self.assertEqual(raw['usedM'],obs['usedM'])
                self.assertEqual(raw['estimateMm'],obs['estimateMm'])
                self.assertAlmostEqual((raw['usedM']-obs['location'])*1000,p['positionErrorMm'])
                self.assertEqual(len(row['sensitivity']),10)
                for test in row['sensitivity']:
                    for root in test['roots']:
                        self.assertAlmostEqual(root['errorMm'],(root['positionM']-obs['location'])*1000)
