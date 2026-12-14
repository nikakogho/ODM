"""Offline checks of the volume search, equilibrium and motion witness."""
from copy import deepcopy
from itertools import product
import json
from math import fsum
import unittest

from scripts import divided_report as report

trials,m = report.trials,report.m
cases,search = trials.cases,trials.cases.search


class DividedTest(unittest.TestCase):
    def test_inventory_and_geometry(self):
        space = search.grids()
        data = m.read(trials.FILE)
        self.assertEqual(data['sources'],cases.hashes())
        rows = search.volume.entries()
        volume = sum(search.volume.litres(r) for r in search.volume.sizes(rows))
        for item in data['runs']:
            result = item['search']
            self.assertEqual(cases.validate(result,space),item['layout'])
            if result['margin']==10:
                options = search.candidates(space,10)
                # Two mandatory rear bands cannot fit together even before
                # adding the other groups or applying mass constraints.
                self.assertTrue(all(a[1]<0 and b[1]<0 and a[2]+b[2]>570 and a[3]+b[3]>280
                                    for a,b in product(options[3],options[4])))
                self.assertIsNone(item['layout'])
            else:
                self.assertEqual(item['layout']['kg'],fsum(v['mass_kg'] for v in rows))
                self.assertAlmostEqual(item['layout']['litres'],volume,places=7)
                self.assertGreaterEqual(item['layout']['gap'],result['margin'])
                invalid = deepcopy(result)
                invalid['bands'][0][1] = 0
                with self.assertRaises(ValueError):
                    cases.validate(invalid,space)

    def test_equilibria_and_limits(self):
        data = report.balance.report()
        self.assertEqual(data,m.read(report.STATICS))
        self.assertEqual(len(data['rows']),546)
        by_margin = {n:[r for r in data['rows'] if r['margin']==n] for n in (0,2,6)}
        self.assertEqual([sum(r['balanced'] for r in v) for v in by_margin.values()],[180,182,182])
        self.assertEqual([sum(r['wallGapMm']<0 for r in v) for v in by_margin.values()],[21,0,1])
        self.assertGreater(min(v['share'] for v in by_margin[2]),.26)
        self.assertGreater(min(v['wallGapMm'] for v in by_margin[2]),5.)

    def test_motion(self):
        data = m.read('project/divided-report.json')
        self.assertEqual(data['sources'],report.hashes())
        self.assertEqual(data['chosen'],2)
        self.assertEqual(data['sample']['2']['both']['overlap'],702)
        layouts = list(trials.layouts().values())
        for row in data['sample'].values():
            self.assertEqual(sum(row['both']['profiles'].values()),row['both']['overlap'])
            self.assertEqual(sum(row['both']['clips'].values()),row['both']['overlap'])
            self.assertEqual(row['both']['drawings'],8606)
        for n in (28,56):
            witness = data['example']
            check = trials.check(dict(id='middle',n=n,frames=[witness['pose']],layouts=layouts,direct=True))
            self.assertEqual(sorted(check[0][1]),sorted(witness['hits']))
        ref = report.pb.references()[0]
        short = next(p for p in m.profiles() if p['id']=='short')
        for bound in data['shortBounds']:
            actual = report.exclusion(ref,short,bound['origin'],data['perShape']['short'])
            self.assertEqual(actual,bound)
            self.assertLess(bound['momentCeilingNm'],-27)
