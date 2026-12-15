"""Control hashes, both independent time steps and failed returns."""
import unittest
from scripts import nine_revised as work


class Revised(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = work.b.read(work.OUTPUT)

    def test_transfer(self):
        self.assertEqual(self.d['sources'],work.sources())
        self.assertIsNone(self.d['validatedRange'])
        self.assertIsNone(self.d['physicalFit'])
        c = self.d['calibration']
        self.assertTrue(c['hold']['passed'])
        self.assertAlmostEqual(c['lowerMassChangeKg'],.115824,places=6)
        self.assertAlmostEqual((c['matchM']-c['oldMatchM'])*1000,-.02931,places=5)
        for metric,key in [('paidM','matchM'),('tensionN','pullN')]:
            values = c['hold']['initial'][metric]
            self.assertEqual(len(values),2)
            for x in values:
                self.assertAlmostEqual(x,c[key],places=6)

    def test_return(self):
        prior = work.b.read(work.bias.OUTPUT)
        self.assertEqual([r['dt'] for r in self.d['results']],[.0005,.00025])
        for result in self.d['results']:
            old, = [r for r in prior['rows'] if r['kg']==120 and r['variant']=='earlier'
                    and r['dt']==result['dt']]
            self.assertEqual(result['controlHash'],old['motion'][0]['rawHash'])
            self.assertEqual(result['controlTrace'],old['motion'][0]['motion']['traceHash'])
            self.assertIsNone(result['ascentStop'])
            self.assertEqual([x['biasMm'] for x in result['rows']],[-2,0,2])
            motions = [x['motion'] for x in result['rows']]
            self.assertEqual(len({m['prefixHash'] for m in motions}),1)
            self.assertEqual(len({m['observation']['location'] for m in motions}),1)
            failed,exact,positive = motions
            self.assertEqual(failed['stop'],'traction or line force')
            self.assertIsNone(failed['load'])
            self.assertTrue(22<failed['endS']<23)
            self.assertEqual(exact['deltaMm'],0)
            for m in (exact,positive):
                self.assertEqual(m['endS'],24)
                self.assertIsNone(m['stop'])
                self.assertLessEqual(m['load']['minFraction'],m['load']['endFraction'])
            self.assertAlmostEqual(exact['load']['endFraction'],1,places=3)
            self.assertTrue(.85<positive['load']['endFraction']<.87)
