"""Cross-check the standing controls, denominator comparison and replay aggregation."""
import unittest

from scripts import chest_entry as study


class ChestEntry(unittest.TestCase):
    def test_aggregate_controls(self):
        d = study.read(study.OUTPUT)
        self.assertEqual(d['sources'],study.sources())
        self.assertEqual((d['drawings'],d['gearKg'],d['samplesPerReplay']),(64,30,121))
        self.assertEqual(d['maxRimMismatchUnits'],0)
        self.assertEqual([(c['kg'],c['profile']) for c in d['cases']],
                         [(60,'short'),(60,'tall'),(120,'short'),(120,'tall')])
        for name in ('fitVerified','freeEdgeMotion','materialStrain'):
            self.assertIsNone(d[name])
        old = study.read(study.chest.OUTPUT)
        for k,m in [('original','standard'),('resampled','resampled')]:
            self.assertEqual(d['standing'][k]['beyond'],old['cases'][m]['original']['beyond'])
        self.assertEqual(d['anyMotion']['direct'],dict(chest=0,beyond=0,belt=0))
        self.assertEqual([d['anyMotion'][k]['beyond'] for k in study.METHODS],[50,52,0])

    def test_sensitivity(self):
        cases = study.read(study.OUTPUT)['cases']
        self.assertEqual(sum(c['paired']['peakMm']['improved'] for c in cases),254)
        self.assertEqual(sum(c['paired']['commonPeak']['improved'] for c in cases),96)
        for c in cases:
            a,b,d = (c['methods'][k] for k in study.METHODS)
            self.assertEqual(a['worstPeak'],b['worstPeak'])
            self.assertEqual(a['worstPeak'],a['worstCommon'])
            self.assertEqual(c['paired']['peak']['worse'],64)
            self.assertEqual(c['paired']['beyond']['removed'],b['drawings']['beyond'])
            self.assertLess(d['worstMm'],a['worstMm'])
            self.assertLess(abs(d['worstCommon']-a['worstPeak']),.004)
            self.assertEqual(a['samples']['chest'],64*121)
            for row in (a,b,d):
                self.assertEqual(row['samples']['belt'],0)
                for key in study.FIELDS:
                    self.assertLessEqual(row['drawings'][key],row['samples'][key])
                    self.assertLessEqual(row['samples'][key],row['drawings'][key]*121)

    def test_repeated_samples(self):
        a = dict(peak=10.,peakMm=2.,commonPeak=10.,chest=121,beyond=20,belt=0)
        b = dict(a,beyond=0)
        d = dict(a,peak=11.,peakMm=1.,commonPeak=5.,chest=0,beyond=0,belt=3)
        r = dict(original=a,resampled=b,direct=d)
        result = study.summarize([r,r])
        self.assertEqual(result['paired']['belt'],dict(added=2,removed=0))
        self.assertEqual(result['paired']['beyond']['removed'],0)
        self.assertEqual(result['methods']['original']['drawings']['beyond'],2)
        self.assertEqual(result['methods']['original']['samples']['beyond'],40)
        with self.assertRaisesRegex(ValueError,'Mesh-only'):
            study.summarize([dict(r,resampled=dict(b,peakMm=3.))])
