"""Offline checks on the aggregate inputs and synthetic in-memory pairing."""
import json
import unittest
from unittest.mock import patch

from scripts import nine_depth_inputs as study


class DepthInputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.old = study.read(study.fit.OUTPUT)

    def test_frozen_sample(self):
        d = self.data
        self.assertEqual(d['sources'], study.sources())
        self.assertEqual(d['revision'], study.rig.fit_study.REVISION)
        for key in ('eligible', 'seed', 'drawings', 'changedLower', 'adjustedMmCounts'):
            self.assertEqual(d[key], self.old[key])
        self.assertEqual((d['eligible'], d['drawings'], d['changedLower']), (5428,64,2))
        self.assertEqual(len(set(study.pilot.indices(d['eligible']))), 64)
        self.assertEqual(d['surveyFields'], study.FIELDS)
        self.assertNotIn('rows', d)
        self.assertNotIn('profile', d)
        for key in ('balance', 'populationCoverage', 'physicalFit'):
            self.assertIsNone(d[key])

    def test_coverage_and_units(self):
        d = self.data
        dimensions = d['dimensions']
        self.assertEqual(set(dimensions), {'kg', 'planeMm', *study.rig.MM, *study.FIELDS})
        for item in [*dimensions.values(), *d['drawing'].values(), d['footMinusOutlineMm']]:
            self.assertEqual((item['n'],item['missing']), (64,0))
            self.assertLessEqual(item['min'], item['median'])
            self.assertLessEqual(item['median'], item['max'])
        self.assertEqual(d['massEndpoints'], {'60':0,'120':0})
        for key, expected in [('kg',(60.3,85.2,113.2)), ('footMm',(219,269.5,316)),
                              ('stature',(1566,1739,1955)), ('planeMm',(135,162.5,195))]:
            self.assertEqual(tuple(dimensions[key][k] for k in ('min','median','max')), expected)
        self.assertEqual(d['footLongerThanOutline'], 64)
        for k, diff in [('min',2.5), ('median',28.93125), ('max',58.375)]:
            self.assertAlmostEqual(d['footMinusOutlineMm'][k], diff)
            for axis, units in [('heelMm',25), ('toeMm',55), ('outlineMm',88)]:
                self.assertAlmostEqual(d['drawing'][axis][k], dimensions['stature'][k]*units/640)
        self.assertLess(d['drawing']['floorMm']['max'],0)

    def test_mass_depth_counts(self):
        groups = self.data['massBands']
        self.assertEqual([g['n'] for g in groups], [28,29,7])
        self.assertEqual([g['atLeast165'] for g in groups], [5,20,7])
        for group in groups:
            self.assertEqual(group['n'], group['atMost155'] + group['at160'] + group['atLeast165'])
        old = self.old['adjustedMmCounts']
        for key, test in [('atMost155', lambda x:x<=155), ('at160', lambda x:x==160),
                          ('atLeast165', lambda x:x>=165)]:
            self.assertEqual(sum(g[key] for g in groups), sum(n for x,n in old.items() if test(int(x))))

    def test_missing_measurements(self):
        extra = study.dimensions({'footlength':'255', 'heelbreadth':'', 'balloffootlength':'0'})
        self.assertEqual(extra['footMm'],255)
        self.assertTrue(all(v is None for k,v in extra.items() if k!='footMm'))
        self.assertEqual(study.stats([None,55,65]),
                         dict(n=2,missing=1,min=55,median=60.,max=65))
        self.assertIsNone(study.stats([None])['median'])

    def test_synthetic_order_and_mass_conversion(self):
        # Artificial inputs distinguish the source survey index from the
        # selected position and exercise both inclusive mass endpoints.
        pop = [None]*5428
        geometry = []
        for i,index in enumerate(study.pilot.indices(5428)):
            mass = [600,800,1000,1200][i%4]
            pop[index] = dict(dict.fromkeys(study.rig.MM, 1), stature=1600+i, mass=mass,
                              extra=study.dimensions({'footlength':str(210+i)}))
            geometry.append(dict(planeMm=155, lower=i<2))
        old = dict(self.old, adjustedMmCounts={'155':64})
        with patch.object(study.pilot.survey,'survey',return_value=pop), \
             patch.object(study,'read',return_value=old), \
             patch.object(study.subprocess,'check_output',return_value=json.dumps(geometry)):
            rows = study.paired()
            self.assertEqual([r['kg'] for r in rows], [60.,80.,100.,120.]*16)
            for i,r in enumerate(rows):
                self.assertEqual((r['footMm'],r['profile']['stature'],r['lower']), (210+i,1600+i,i<2))
            old['adjustedMmCounts'] = {'160':64}
            with self.assertRaisesRegex(ValueError, 'adjustment choices'):
                study.paired()
