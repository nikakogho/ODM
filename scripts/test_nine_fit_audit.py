"""Offline checks that the storage audit reuses the correct fit comparison."""
import unittest

from scripts import nine_fit_audit as study


class FitAudit(unittest.TestCase):
    def test_cohorts(self):
        data = study.read(study.OUTPUT)
        self.assertEqual(data['sources'],study.sources())
        ref = study.read(study.joint.OUTPUT)
        self.assertEqual((data['drawings'],data['stepMm'],data['variant']),(128,10,'right'))
        selected = [r for r in ref['rows'] if r['group']=='all' and r['variant']==data['variant']]
        self.assertEqual(sum(r['cases']['both']['allClear'] for r in selected),108)
        profiles = study.read('project/rig-profiles.json')['profiles']
        self.assertEqual(len(set(data['dimensions'])),13)
        for r in data['rows']:
            p, = [v for v in profiles if v['id']==r['shape']]
            self.assertTrue(all(p[k]>0 for k in data['dimensions']))
            self.assertEqual(r['surveyMatches'],0)
        self.assertFalse(data['storageIncluded'])
        self.assertIsNone(data['loadedMotion'])
        self.assertIsNone(data['physicalFit'])

    def test_geometry_and_balance(self):
        data = study.read(study.OUTPUT)
        self.assertTrue(study.guard.WORKER.startswith(study.joint.pair.cases.curve))
        self.assertEqual(data['originalPoses'],51)
        self.assertEqual(data['extraFrames'],[['01_02',i] for i in [1292,1312,1313,1314,1315,1318,1319]])
        self.assertEqual([r['shape'] for r in data['rows']],['short','middle','tall'])
        for r in data['rows']:
            self.assertEqual(r['planeMm'],160 if r['shape']=='tall' else 155)
            self.assertEqual(r['minimumKg'],dict(nominal=60,allowance=60,both=60))
            self.assertEqual([c['mesh'] for c in r['checks']],[28,56])
            for check in r['checks']:
                self.assertEqual(check['poses'],58)
                self.assertEqual(check['conflicts'],[])
