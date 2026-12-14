"""Audit public bounds, pairing and totals without downloading survey records."""
import unittest

from scripts import ascent_panels as a

s = a.study


class AscentPanels(unittest.TestCase):
    def test_nested_bounds(self):
        data = s.read(s.OUTPUT)
        self.assertEqual(data['sources'],s.sources())
        for metric in ('edge','path'):
            table = data[metric]
            for hist in table['limiting'].values():
                self.assertEqual(sum(hist.values()),5428)
            for group in ('upper','hip','combined'):
                for stat in ('median','p95','worst'):
                    cells = [table[group][k][stat] for k in ('family','panel','local','noTurns')]
                    self.assertEqual(cells,sorted(cells,reverse=True))
            for row in table['change'].values():
                self.assertEqual(row['worse'],0)
                self.assertEqual(sum(row.values()),5428)
        self.assertEqual(data['edge']['combined']['family'],s.read(s.frozen.OUTPUT)['summary']['hindsight']['all'])
        self.assertEqual(data['edge']['limiting']['pair']['right-step to left-bent'],5410)

    def test_drawings(self):
        data = a.read(a.OUTPUT)
        self.assertEqual(data['sources'],a.sources())
        rows = data['drawings']
        self.assertEqual(sorted(r['id'] for r in rows),sorted(p['id'] for p in a.read('project/rig-profiles.json')['profiles']))
        self.assertEqual(a.summary([r['control'] for r in rows]),data['control'])
        self.assertEqual([c['kg'] for c in data['cases']],[60,90,120])
        for i,c in enumerate(data['cases']):
            self.assertGreater(c['count'],500)
            self.assertLess(c['degrees'][0],c['degrees'][1])
            for k in ('ascent','withStanding'):
                scores = [r['runs'][i][k] for r in rows]
                self.assertEqual(dict(a.summary(scores),smallerLocal=13),c[k])
                for v,r in zip(scores,rows,strict=True):
                    self.assertLess(v['local'],r['control']['local'])
                    for m in v:
                        self.assertLessEqual(v[m],r['runs'][i]['withStanding'][m]+1e-8)


if __name__=='__main__':
    unittest.main()
