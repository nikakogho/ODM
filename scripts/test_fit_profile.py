"""Offline controls for the one-section drawing comparison."""
from fractions import Fraction as F
import json
import math
import unittest

from scripts import fit_profile as study


class Controls(unittest.TestCase):
    def test_area_matching_and_negative_width_difference(self):
        # Radius weights 100 and 200. One case gets the full area increase.
        additions, info = study.allocation([(-8,180), (20,380)])
        self.assertEqual(additions['hip'], [0,F(15,2)])
        self.assertEqual(info['k'], .375)
        self.assertAlmostEqual(info['meanAddedAreaMm2']['hip'], 750*math.pi)
        self.assertNotEqual(info['meanIncreaseMm']['fixed'], info['meanIncreaseMm']['hip'])
        with self.assertRaises(ValueError):
            study.allocation([(0,200),(-12,250)])

    def test_tangency_included_and_both_axes_count_once(self):
        gaps = study.signed_gaps([(80,250),(80,120),(0,251),(0,120)], [0]*4, .25, .08)
        self.assertEqual(gaps[0],(0,0))
        self.assertEqual(gaps[2],(10,F(-1,25)))
        r = study.metrics(gaps)
        self.assertEqual([r[k] for k in ('contact','lateral','depth','bothAxes')], [3,2,2,1])
        self.assertEqual(r['minGapMm'], -.04)

    def test_gap_matches_interpolated_guide_rings(self):
        w, d, h = 300, 230, 370
        t = F(44,50)
        radius_x = (1-t)*w/2 + t*(w+h)/4
        radius_z = (1-t)*d/2 + t*d*F(522,1000)
        x, z = study.signed_gaps([(h-w,d)],[5],.44,.03872)[0]
        self.assertEqual(x,F(w,2)+15-radius_x)
        self.assertEqual(z,F(d,2)+10-radius_z)

    def test_changes_and_nearest_rank(self):
        old = [(2,3),(-1,4),(-2,-1),(10,3)]
        new = [(0,3),(1,4),(1,-1),(12,3)]
        delta = study.changes(old,new)
        self.assertEqual((delta['newContact'],delta['removedContact']), (1,1))
        self.assertEqual((delta['newLateral'],delta['removedLateral']), (1,2))
        self.assertEqual((delta['worseAbsolute'],delta['betterAbsolute']), (2,2))
        r = study.metrics([(10+i,1) for i in range(1,21)])
        self.assertEqual((r['p95AbsoluteMm'],r['worstAbsoluteMm'],r['maxExcessMm']), (19,20,20))
        with self.assertRaises(ValueError):
            study.changes([(2,3)],[(2,4)])


class Aggregates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.summary = json.loads(study.PROTOCOL.with_name('summary.json').read_bytes())
        cls.cases = cls.summary['cases']

    def test_pins_budget_and_grid(self):
        self.assertEqual(study.sources(),self.summary['hashes'])
        self.assertEqual(self.summary['surveySha256'],{k:v[1] for k,v in study.forms.fit_study.FILES.items()})
        self.assertEqual(self.summary['gridCells'],study.forms.source_grid()['distinct_pairs'])
        self.assertEqual(self.summary['n'],5428)
        self.assertEqual([(c['alpha'],c['beta']) for c in self.cases],
                         [(a,b) for a in study.PLAN['alpha'] for b in study.PLAN['beta']])
        budget = self.summary['budget']
        self.assertEqual(float(F(budget['exactK'])),budget['k'])
        areas = budget['meanAddedAreaMm2']
        self.assertEqual(areas['fixed'],areas['hip'])
        self.assertEqual(areas['straight'],0)

    def test_independent_axis_effects_and_paired_conservation(self):
        for c in self.cases:
            for key in study.MODES:
                m = c[key]
                self.assertEqual(m['contact'],m['lateral']+m['depth']-m['bothAxes'])
                self.assertEqual(m['minGapMm'],min(m['minLateralMm'],m['minDepthMm']))
                self.assertAlmostEqual(m['worstAbsoluteMm'],max(abs(m['minLateralMm']-10),
                                                               abs(m['maxLateralMm']-10)))
                self.assertEqual(m['depth'],c['straight']['depth'])
                for other in self.cases:
                    if other['alpha'] == c['alpha']:
                        self.assertEqual(m['lateral'],other[key]['lateral'])
                        self.assertEqual(m['meanAbsoluteMm'],other[key]['meanAbsoluteMm'])
                    if other['beta'] == c['beta']:
                        self.assertEqual(m['depth'],other[key]['depth'])
            for k,old,new in [('fixedVsStraight','straight','fixed'),
                              ('hipVsStraight','straight','hip'),('hipVsFixed','fixed','hip')]:
                paired = c['paired'][k]
                self.assertEqual(c[new]['contact']-c[old]['contact'],
                                 paired['newContact']-paired['removedContact'])
                self.assertEqual(c[new]['lateral']-c[old]['lateral'],
                                 paired['newLateral']-paired['removedLateral'])
                self.assertLessEqual(paired['worseAbsolute']+paired['betterAbsolute'],self.summary['n'])
        decision = all(c['hip'][k]<c['fixed'][k] for c in self.cases for k in ['lateral','meanAbsoluteMm'])
        self.assertEqual(decision,self.summary['favourHipForVisualStudy'])


if __name__ == '__main__':
    unittest.main()
