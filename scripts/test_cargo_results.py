"""Cross-check aggregate outcomes, mass properties, candidate geometry and one replay witness."""
from itertools import combinations,product
import unittest
import numpy as np

from scripts import cargo_results as r

layout = r.layout


class CargoResults(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = layout.read(r.OUTPUT)
        cls.cases = r.replay.inputs()
        cls.spatial = layout.read(r.space.OUTPUT)

    def test_sources(self):
        self.assertEqual(self.report,r.combine(self.report['limits'],self.report['example']))
        self.assertEqual(self.spatial['best'],r.space.allowance(self.spatial['groups']))
        self.assertEqual(layout.design(),layout.read(layout.OUTPUT)['selection'])
        self.assertEqual(len(self.report['limits']),18)
        self.assertEqual(self.cases['sampled-rear'],self.cases['sampled-split'])

    def test_poses_and_boxes(self):
        example = self.report['example']
        for n in layout.MESH:
            for name,items in self.cases.items():
                for profile in layout.IDS:
                    hits = layout.trials.check(dict(id=profile,n=n,frames=None,layouts=[items],direct=True))
                    self.assertEqual(hits,[[[]]]*17)
                if name.endswith('split'):
                    hits = layout.trials.check(dict(id=example['profile'],n=n,frames=[example['pose']],
                                                    layouts=[items],direct=True))
                    expected = example['hits'] if name=='selection-split' else []
                    self.assertEqual(sorted(hits[0][0]),sorted(expected))

    def test_contents_and_spacing(self):
        groups = layout.inventory()
        for items in self.cases.values():
            self.assertEqual(len(items),11)
            for row in groups:
                part = [v for v in items if v['key']==row['key']]
                self.assertEqual(len(part),row['qty'])
                for v in part:
                    self.assertEqual(sorted(v['mm']),sorted(row['mm']))
                    self.assertEqual([x*len(part) for x in v['kg']],row['kg'])
                self.assertEqual(part[0]['centre'][0],-part[-1]['centre'][0])
                self.assertEqual(part[0]['centre'][1:],part[-1]['centre'][1:])
            for a,b in combinations(items,2):
                dist = np.abs(np.subtract(a['centre'],b['centre']))-np.add(a['mm'],b['mm'])/2
                self.assertGreaterEqual(max(dist),4)
            for v in items:
                lo = v['centre']-np.array(v['mm'])/2
                hi = v['centre']+np.array(v['mm'])/2
                self.assertTrue(np.all(lo>[-310,-150,-420]) and np.all(hi<[310,420,350]))

    def test_moments(self):
        # Tensor by exact two-point Gauss quadrature on each rectangular axis.
        nodes = np.array(list(product([-1,1],repeat=3)))/np.sqrt(12)
        for case in self.report['layouts']:
            boxes = self.cases[case['key']]
            for i,row in enumerate(case['properties']):
                pts = np.vstack([b['centre']+nodes*b['mm'] for b in boxes])
                w = np.repeat([b['kg'][i]/8 for b in boxes],8)
                centre = np.average(pts,axis=0,weights=w)
                np.testing.assert_allclose(centre,row['centreMm'],atol=1e-10)
                self.assertAlmostEqual(sum(w)+row['missingUpperKg'],24)
                axes = [np.cross((pts-centre)/1000,v) for v in np.eye(3)]
                tensor = [[np.sum(w[:,None]*a*b) for a in axes] for b in axes]
                np.testing.assert_allclose(tensor,row['inertiaKgM2'],atol=1e-12)
                self.assertAlmostEqual(row['bestMm'],(w@pts[:,2]+row['missingUpperKg']*350)/24)

    def test_geometry_and_balance(self):
        results = layout.read(r.replay.OUTPUT)['results']
        for key,v in results.items():
            self.assertEqual([v[k]['drawings'] for k in ('poses','sample','held')],[51,1986,21744])
            for group in v.values():
                self.assertEqual(sum(group['perShape']),group['overlap'])
                self.assertLessEqual(max(group['perMesh']),group['overlap'])
                self.assertGreaterEqual(sum(group['perMesh']),group['overlap'])
            if key.startswith('sampled'):
                self.assertTrue(all(group['overlap']==0 for group in v.values()))
        self.assertEqual([v['overlaps'] for v in self.report['layouts']],[1519,2172,0])
        self.assertEqual([[p['excluded'] for p in v['properties']] for v in self.report['layouts']],
                         [[18,18],[0,0],[18,18]])
        self.assertGreater(min(x['bestMm'] for x in self.spatial['best']),
                           max(v['minDepthMm'] for v in self.report['limits']))
