"""Verify the standing transformation by independently balancing point moments."""
from dataclasses import fields
from hashlib import sha256
from itertools import product
import unittest

from scripts import nine_depth_stance as stance, nine_region_stance as study


class Stance(unittest.TestCase):
    def test_relocate_mass(self):
        base = stance.Frame(.05,-.018,-.20,20.,18.,3.,-.3,9.81,300.,.45,30.5115,.55)
        for kg,stored,centre in product((60,81.2,120),(0.,.3255,.82),(-137.1,-18.,0.,40.)):
            model = study.moved(base,stored,centre)
            for f in fields(base):
                if f.name not in ('gear','frame_moment'):
                    self.assertEqual(getattr(model,f.name),getattr(base,f.name))
            fixed = base.gear - 50*.082
            self.assertAlmostEqual(model.gear,fixed+10*.082+.93)
            # Recover the original total signed first moment from the heel
            # margin. Remove the entire line and return its two fractions.
            heel = 25*1700/640
            initial = (base.margin(kg,1700,155)-heel)*(kg+base.gear)/1000
            without = initial-50*.082*base.leg
            expected = without+(.82-stored)*base.leg+(stored+.93)*centre/1000
            observed = (model.margin(kg,1700,155)-heel)*(kg+model.gear)/1000
            self.assertAlmostEqual(expected,observed,places=12)

    def test_archived_static_controls(self):
        d = study.read('project/nine-region-stance.json')
        archive = study.read('project/nine-region-mass.json')
        self.assertEqual(len(d['controls']),4)
        self.assertEqual(d['addedKg'],.93)
        seen = set()
        for r in d['controls']:
            match, = [v for v in archive['rows'] if v['addedKg']==d['addedKg']
                      and all(v[k]==r[k] for k in ('shape','kg','dt'))]
            self.assertAlmostEqual(r['storedKg'],.082*(10-2*match['paidEachM']))
            self.assertAlmostEqual(d['gearKg'],match['gearKg'])
            self.assertAlmostEqual(r['heelMm'],match['static']['heelMm'],places=7)
            self.assertLess(abs(r['errorMm']),1e-7)
            seen.add((r['shape'],r['kg'],r['dt']))
        self.assertEqual(len(seen),4)
        for key in ('physicalFit','actualPacking','adjustmentVerified','loadedMotion'):
            self.assertIsNone(d[key])
        self.assertTrue(d['sources'])
        for path,pin in d['sources'].items():
            self.assertEqual(pin,sha256((study.ROOT/path).read_bytes()).hexdigest(),path)

    def test_standing_cohorts(self):
        d = study.read('project/nine-region-stance.json')
        common, = [r for r in study.read('project/nine-region-interior.json')['rows'] if r['pose']=='all']
        expected = {'all128':common['all']['drawings'],'prior108':common['prior']['drawings'],
                    'geometry':116,'storage':common['all']['clear'],'priorMatched':common['prior']['clear']}
        self.assertEqual(d['framesPerDrawing'],9)
        self.assertEqual(d['wearerKg'],[60,120])
        self.assertEqual(len(d['rows']),5)
        self.assertEqual(len({r['case'] for r in d['rows']}),5)
        summary, = [r for r in d['rows'] if r['case']=='joint']
        others = [r for r in d['rows'] if r['case']!='joint']
        for name in (*expected,'matched'):
            self.assertEqual(summary[name]['worst60Mm'],min(r[name]['worst60Mm'] for r in others))
            self.assertLessEqual(summary[name]['pass60'],min(r[name]['pass60'] for r in others))
            self.assertEqual(summary[name]['minimumKg'],max(r[name]['minimumKg'] for r in others))
        for r in d['rows']:
            for name,count in expected.items():
                values = r[name]
                self.assertEqual(values['drawings'],count)
                self.assertLessEqual(values['pass60'],values['pairedPass'])
                self.assertLessEqual(values['pairedPass'],count)
                self.assertEqual(values['pass60']==count,values['minimumKg']==60)
                self.assertEqual(values['pass60']==count,values['worst60Mm']>1e-8)
            self.assertGreaterEqual(r['matched']['drawings'],116+expected['storage']-128)
            for key,before in [('all128',d['priorNominal60']),('prior108',108),('geometry',115),
                               ('priorMatched',88)]:
                self.assertEqual(r[key]['pass60'],before+r[key]['gained']-r[key]['lost'])
            for a,b in [('all128','geometry'),('geometry','prior108'),('prior108','priorMatched'),
                        ('geometry','matched'),('storage','matched'),('matched','priorMatched')]:
                for key in ('pass60','pairedPass'):
                    self.assertGreaterEqual(r[a][key],r[b][key])
                    self.assertLessEqual(r[a][key]-r[b][key],r[a]['drawings']-r[b]['drawings'])
                self.assertLessEqual(r[a]['worst60Mm'],r[b]['worst60Mm'])
