import json
import unittest
import numpy as np

from scripts import pack_frames, pack_markers, pack_offset, pack_distribution, pack_uncertainty, block_volume


class DistributionTest(unittest.TestCase):
    def read(self,module):
        name = module.__name__.split('.')[-1].replace('_','-')
        row = json.loads((block_volume.ROOT/'project'/(name+'.json')).read_bytes())
        self.assertEqual(row['sources'],module.hashes())
        return row

    def test_sequences(self):
        groups = [[('a',10,1),('a',11,1),('a',12,1),('a',14,1),('a',15,0),('a',16,1),
                   ('b',17,1)],[('b',18,1)]]
        self.assertEqual(pack_frames.sequences(groups),dict(n=5,missed=4,longest=3))

    def test_frame_totals(self):
        data = self.read(pack_frames)
        self.assertEqual(sum(v['scheduled']+v['between'] for v in data['schedule'].values()),7910)
        for grid in data['grids'].values():
            self.assertEqual(grid['all']['n'],13*7910)
            self.assertEqual(grid['sampled']['n'],13*662)
            for m in pack_frames.MODES:
                for k in pack_frames.KEYS:
                    total = grid['all'][m][k]['any']
                    self.assertEqual(total,sum(grid[g][m][k]['any'] for g in ('sampled','between')))
                    self.assertEqual(total,sum(v[m][k]['any'] for v in grid['byBuild'].values()))
                    self.assertEqual(total,sum(v[m][k]['any'] for v in grid['byClip'].values()))
                    self.assertLessEqual(grid['sequences'][m][k]['n'],total)
            self.assertEqual(grid['sampled']['pivot']['centre']['any'],52)
            self.assertEqual(grid['sampled']['pivot']['bottom']['any'],0)

            self.assertEqual(grid['between']['pivot']['bottom'],dict(any=18,byName={'L yoke':18}))
            self.assertEqual(grid['all']['trunk']['bottom'],dict(any=1,byName={'Waist':1}))
            self.assertEqual(grid['sequences']['pivot']['bottom'],dict(n=13,missed=13,longest=2))

    def test_four_points(self):
        data = self.read(pack_markers)
        original = self.read(pack_frames)
        self.assertEqual(data['kept']+data['missing'],3728)
        for n,row in data['grids'].items():
            self.assertEqual([r['index'] for r in row['events']],[1238,1239,1383])
            self.assertEqual(row['alternative']['pivot']['bottom']['any'],0)
            self.assertEqual(row['alternative']['trunk']['bottom']['any'],0)
            for mode in pack_frames.MODES:
                self.assertEqual(row['original'][mode]['bottom'],original['grids'][n]['all'][mode]['bottom'])
                self.assertEqual(sum(r['original'][mode] for r in row['events']),row['original'][mode]['bottom']['any'])
                for label in ('original','alternative'):
                    self.assertEqual(row[label]['n'],data['kept']*13)
                    for k in pack_frames.KEYS:
                        self.assertLessEqual(row['shared'][mode][k],row[label][mode][k]['any'])

    def test_unit_transform(self):
        data = self.read(pack_offset)
        actual = np.array([[[0,0,-2],[0,3,-2]],[[2,0,0],[2,0,-3]]])
        self.assertTrue(np.allclose(pack_offset.check(actual,3,2),[[0,3,0],[0,0,-3]]))
        with self.assertRaises(ValueError):
            pack_offset.check(np.asarray([[[0,2,0],[0,5,0]]]),3,2)
        for w,r in data['standing'].items():
            self.assertAlmostEqual(r['up'],data['groupKg']*139.3/(int(w)+data['retainedKg']),places=5)
            self.assertAlmostEqual(r['rear'],data['groupKg']*84.1/(int(w)+data['retainedKg']),places=5)

    def test_partitions(self):
        data = self.read(pack_distribution)
        self.assertEqual(data,pack_distribution.report())
        self.assertEqual(data['verified'],132)
        self.assertEqual(data['closestMass']['gapKg'],data['relaxedGapKg'])
        self.assertGreater(data['closestCentre']['gapKg'],data['closestMass']['gapKg'])
        self.assertLess(data['closestCentre']['nearestMm'],data['closestMass']['nearestMm'])
        self.assertTrue(np.all(np.prod(pack_distribution.FLIPS,axis=1)==1))

    def test_correlated_stress(self):
        data = self.read(pack_uncertainty)
        self.assertEqual(data,pack_uncertainty.report())
        rows = block_volume.entries()
        signs = pack_uncertainty.corners(rows)
        self.assertEqual(signs.shape,(512,17))
        motors = [i for i,row in enumerate(rows) if row['group']=='motor']
        self.assertTrue(np.all(signs[:,motors[0]]==signs[:,motors[1]]))
        chosen = data['selected']
        for t in ('10','25'):
            for row in chosen.values():
                self.assertGreaterEqual(row[t]['distanceMm'],row['distanceMm'])
                self.assertGreaterEqual(row[t]['gapKg'],row['gapKg'])
                self.assertGreaterEqual(row[t]['distanceMm'],chosen['minDistance'+t][t]['distanceMm'])
                self.assertGreaterEqual(row[t]['gapKg'],chosen['minGap'+t][t]['gapKg'])
