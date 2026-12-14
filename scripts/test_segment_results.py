"""Offline validation of the inventory, the paired comparison and the depth condition."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import unittest

from scripts import segment_results as results, segment_limit as limit


cases = results.cases
depth = limit.depth


def read(name):
    return json.loads((cases.ROOT/'project'/('segment-'+name+'.json')).read_bytes())


class SegmentTest(unittest.TestCase):
    def test_ledger(self):
        actual = cases.inventory.report()
        self.assertEqual(actual,read('inventory'))
        retained = [i for g in actual['groups'].values() for i in g['indices']]
        self.assertEqual(len(retained),103)
        self.assertEqual(len(set(retained)),103)
        self.assertIsNone(actual['actualLowerFraction'])
        f = cases.fractions()
        self.assertLess(f['linked'],.4)
        self.assertTrue(.4<f['boxes']<.45)
        for label,value in f.items():
            self.assertAlmostEqual(actual['equipmentKg']*(1-value),actual['scenarios'][label]['upperKg'])

    def test_case_inputs(self):
        original = dict(person={},equipment=dict(lower_fraction=.45))
        configure = cases.primary.configuration
        for f in cases.fractions().values():
            with cases.allocation(f):
                adjusted = cases.primary.configuration(original,62)
                self.assertEqual(adjusted,dict(person=dict(lower_fraction=.55),
                    equipment=dict(lower_fraction=f,mass_kg=62)))
                with self.assertRaises(ValueError):
                    cases.primary.configuration(dict(person={},equipment=dict(lower_fraction=f)),62)
        self.assertIs(configure,cases.primary.configuration)
        self.assertEqual(original['equipment'],dict(lower_fraction=.45))
        with self.assertRaises(ValueError),cases.allocation(.45):
            pass

    def test_run(self):
        report = read('results')
        self.assertEqual(report['sources']['protocol'],cases.PLAN)
        self.assertEqual(report['sources']['study'],cases.hashes())
        self.assertEqual(report['reducerSha256'],sha256(Path(results.__file__).read_bytes()).hexdigest())
        fields = ('kg','assignment','sign')
        def key(v):
            return tuple(v[k] for k in fields)
        self.assertCountEqual(map(key,report['pairs']),product([60,110,120],cases.fractions(),[0,1,-1]))
        self.assertEqual(len(report['rows']),36)
        for pair in report['pairs']:
            group = [r for r in report['rows'] if key(r)==key(pair)]
            self.assertEqual([v['dt_s'] for v in group],[.0005,.00025])
            self.assertEqual([v['support']['minimum_share'] for v in group],pair['minimum'])
            self.assertEqual(pair['status'],results.assess(group,pair))
            self.assertTrue(all(v['execution_completed'] for v in group))
            self.assertEqual(results.assess([{},group[1]],pair),'incomplete')
            self.assertEqual(results.assess(group,dict(pair,same_start=False)),'unverified')
            if pair['status']=='met':
                self.assertGreaterEqual(min(pair['minimum']),.1)
                self.assertEqual(results.assess([dict(group[0],frameError='error'),group[1]],pair),'unverified')
            if pair['kg']==120 and pair['sign']==1:
                if pair['assignment']=='boxes':
                    self.assertLess(max(pair['minimum']),.06)
                    self.assertEqual(pair['status'],'contact')
                else:
                    self.assertEqual(pair['terminalFaults'],['BODY_TILT_LIMIT']*2)
                    self.assertNotEqual(pair['status'],'met')

    def test_inversion(self):
        with self.assertRaises(ValueError):
            depth.depth_variance([1,2,3])
        for m,v,d,s in [(2,25,5,0),(35,30500,210,4500),(1,2,3,80)]:
            u = limit.needed(m,v,d,s)
            # Centroid of the unconstrained remainder cancels the rear group.
            def moment(rest):
                return (m*(d*d+s)+rest*(m*d/rest)**2)/(m+rest)
            self.assertAlmostEqual(moment(u),v)
            self.assertGreater(moment(.999*u),v)
            self.assertLess(moment(1.001*u),v)

    def test_depth(self):
        evidence = read('depth')
        self.assertEqual(evidence['sources'],depth.hashes())
        self.assertEqual(len(evidence['inputs']),10)
        self.assertEqual(len(evidence['cases']),14)
        for row in evidence['cases']:
            for gap,counts in row['gaps'].items():
                self.assertEqual(counts['placementsPossibleAnywhere'],0)
                self.assertAlmostEqual(counts['bestShortfallMm'],
                    evidence['minimumMidpointMm']+int(gap)-row['bestUniformLimitMm'],places=5)
        bounds = limit.report()
        self.assertEqual(bounds,read('limit'))
        at11 = next(v for v in bounds['rows'] if v['gapMm']==11)
        self.assertEqual([v['personKg'] for v in at11['people'] if v['anySplitCount']],[100,110,120])
        self.assertTrue(at11['people'][3]['pointEntriesAny'])
        self.assertLess(at11['people'][-1]['maximumLowerFraction'],.161)
