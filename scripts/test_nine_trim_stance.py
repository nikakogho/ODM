"""Independent moment and archived cohort checks for the trimmed region."""
from dataclasses import replace
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import unittest

from scripts import nine_depth_stance as stance, nine_region_stance as prior, nine_trim_stance as study

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT / f'project/nine-{name}.json').read_bytes())


class TrimStance(unittest.TestCase):
    def test_signed_margin_shift(self):
        base = stance.Frame(.05,-.018,-.20,20.,18.,3.,-.3,9.81,300.,.45,30.5115,.55)
        for kg,stored,delta in product((60,81.2,120),(0.,.3255,.82),(-80.,0.,47.1)):
            old = prior.moved(base,stored,-28.)
            new = study.reframe(old,stored,-28.,-28.+delta)
            self.assertEqual(replace(new,frame_moment=old.frame_moment),old)
            self.assertAlmostEqual(new.frame_moment,prior.moved(base,stored,-28.+delta).frame_moment)
            shift = new.margin(kg,1700,155)-old.margin(kg,1700,155)
            self.assertAlmostEqual(shift,(stored+.93)*delta/(kg+old.gear),places=11)

    def test_controls_and_depth(self):
        d = read('trim-stance')
        prev = read('region-stance')
        self.assertEqual(d['gearKg'],prev['gearKg'])
        self.assertEqual(d['addedKg'],.93)
        self.assertCountEqual(d['storedKg'],[r['storedKg'] for r in prev['controls']])
        grid = read('region')
        trim = read('region-trim')
        self.assertEqual(d['cellsPerSide'],len(trim['cells']))
        for key,region in [('oldDepthMm',grid),('newDepthMm',trim)]:
            z = [c[2] for c in region['cells']]
            centre = grid['offsets'][2]+.5+sum(z)/len(z)
            self.assertAlmostEqual(d[key],grid['originMm'][2]+centre*grid['stepMm'])
        self.assertTrue({'project/nine-region-trim.json','project/nine-region-stance.json',
                         'project/nine-region.json','scripts/nine_trim_stance.py'} <= set(d['sources']))
        for path,pin in d['sources'].items():
            self.assertEqual(pin,sha256((ROOT/path).read_bytes()).hexdigest(),path)
        for key in ('physicalFit','actualPacking','adjustmentVerified','loadedMotion'):
            self.assertIsNone(d[key])

    def test_common_drawings(self):
        d = read('trim-stance')
        prev, = [r for r in read('region-stance')['rows'] if r['case']=='joint']
        old,new = d['rows']
        self.assertEqual((old['case'],new['case']),('original','trimmed'))
        for group in ('all128','matched'):
            for key in ('pass60','drawings','pairedPass','minimumKg','worst60Mm'):
                self.assertAlmostEqual(old[group][key],prev[group][key])
        self.assertEqual(new['matched']['drawings'],read('region-trim')['rows']['all']['geometry60'])
        self.assertEqual(old['old89']['pass60'],89)
        # On common cohorts the worst margin can switch between stored masses.
        shifts = [(s+.93)*(d['newDepthMm']-d['oldDepthMm'])/(60+d['gearKg']) for s in d['storedKg']]
        for group,count in [('old89',89),('all128',128)]:
            self.assertEqual(old[group]['drawings'],count)
            self.assertEqual(new[group]['drawings'],count)
            change = new[group]['worst60Mm']-old[group]['worst60Mm']
            self.assertTrue(min(shifts)-1e-8<=change<=max(shifts)+1e-8)
        for row in (old,new):
            self.assertEqual(row['old89']['pass60'],row['retained'])
            self.assertEqual(row['retained']+row['lost'],old['matched']['pass60'])
            self.assertEqual(row['retained']+row['gained'],row['matched']['pass60'])
            self.assertEqual(row['missGeometry']+row['missStorage']+row['matched']['drawings'],128)
            self.assertEqual(row['missStanding']+row['matched']['pass60'],row['matched']['drawings'])
            for group in ('old89','matched','all128'):
                r = row[group]
                self.assertTrue(0<=r['pass60']<=r['pairedPass']<=r['drawings'])
                self.assertEqual(r['minimumKg']==60,r['pass60']==r['drawings'])
                self.assertEqual(r['worstPairedMm']>1e-8,r['pairedPass']==r['drawings'])
