"""Offline mass, equilibrium and support checks for the raised reserve."""
from collections import Counter
from dataclasses import replace
from itertools import product
from math import cos, sin
import unittest

from scripts import nine_raised_balance as study
from scripts.nine_depth_stance import Frame


class Synthetic(unittest.TestCase):
    frame = Frame(angle=.068, leg=-.018, frame_moment=.106, carried_above=20.01,
                  box_mass=19.81, y=4.276, z=-.625, gravity=9.80665,
                  spring=300., limit=.349, gear=30.511495584, fraction=.55)

    def test_unshifted_control_and_edges(self):
        f = self.frame
        for kg in (60,90,120):
            r = study.solve(f,kg,1550,170,0,.15,.2)
            self.assertAlmostEqual(r['heelMm'],f.margin(kg,1550,170),places=9)
            self.assertEqual(r['status'],'heel' if kg==60 else 'ok')
        front = study.solve(replace(f,frame_moment=25.),90,1550,170,0,0,0)
        self.assertEqual(front['status'],'front')
        self.assertLess(front['frontMm'],0)

    def test_signed_transfer_and_equilibrium(self):
        f = self.frame
        old = study.solve(f,60,1650,155,0,0,0)
        for z in (-.2,.2):
            r = study.solve(f,60,1650,155,2,.15,z)
            self.assertAlmostEqual(r['lowerKg'],old['lowerKg']-2)
            self.assertAlmostEqual(r['upperKg'],old['upperKg']+2)
            self.assertAlmostEqual(r['lowerKgM']-old['lowerKgM'],.036)
            self.assertAlmostEqual(r['yKgM']-old['yKgM'],.3)
            self.assertAlmostEqual(r['zKgM']-old['zKgM'],2*z)
            a = r['angleRad']
            moment = r['yKgM']*sin(a)+r['zKgM']*cos(a)
            self.assertAlmostEqual(moment*f.gravity,f.spring*(a-f.angle),places=9)

    def test_missing_equilibrium_keeps_margins_unknown(self):
        for f,status in ((replace(self.frame,limit=.001),'unbracketed'),
                         (replace(self.frame,spring=1.),'ambiguous')):
            r = study.solve(f,90,1550,170,0,0,0)
            self.assertEqual(r['status'],status)
            for field in ('angleRad','heelMm','frontMm'):
                self.assertIsNone(r[field])


class Archive(unittest.TestCase):
    def test_grid_mass_and_support(self):
        d = study.read(study.OUTPUT)
        self.assertEqual(d['sources'],study.sources())
        prior = study.read('project/nine-reserve-moment.json')
        for key in ('reserveKg','residualKg'):
            self.assertEqual(d[key],prior[key])
        self.assertAlmostEqual(d['reserveKg']+d['residualKg'],4.1)
        for key in ('physicalFit','loadedMotion'):
            self.assertIsNone(d[key])

        def rowkey(r):
            return r['shape'],r['kg'],r['pack']

        def framekey(f):
            return f['frameShape'],f['frameKg']

        old = {rowkey(r):r for r in prior['rows']}
        lower = {(r['shape'],r['kg']):r['lowerKg']
                 for r in study.read('project/nine-ledger.json')['frames']}
        self.assertCountEqual(map(rowkey,d['rows']),product(('short','middle','tall'),
                              (60,90,120),('nominal','allowance')))
        statuses = Counter()
        for row in d['rows']:
            control = old[rowkey(row)]
            self.assertEqual(row['poseHits'],3 if row['shape']=='short' else 2)
            for key in ('gearKg','statureMm','planeMm'):
                self.assertEqual(row[key],control[key])
            total = row['kg']+row['gearKg']
            h = row['statureMm']
            baseline = {framekey(f):f['beforeMm'] for f in control['frames']}
            self.assertCountEqual(map(framekey,row['frames']),lower.keys())
            for f in row['frames']:
                k = framekey(f)
                self.assertEqual(f['beforeMm'],baseline[k])
                self.assertAlmostEqual(f['lowerKg'],.55*row['kg']+lower[k]-d['reserveKg'])
                self.assertAlmostEqual(f['lowerKg']+f['upperKg'],total)
                a = f['angleRad']
                moment = f['lowerKgM']+f['yKgM']*sin(a)+f['zKgM']*cos(a)
                self.assertAlmostEqual(f['heelMm'],25*h/640+1000*moment/total)
                self.assertAlmostEqual(f['frontMm'],55*h/640-1000*moment/total)
                self.assertGreater(min(f['heelMm'],f['frontMm']),0)
                statuses[f['status']] += 1
        self.assertEqual(statuses,d['statuses'])
        self.assertEqual(statuses,{'ok':162})


if __name__=='__main__':
    unittest.main()
