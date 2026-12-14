import json
import unittest
from scripts import block_volume, block_fit, pack_motion, pack_pose, pack_height


class VolumeTests(unittest.TestCase):
    def read(self,module):
        name = module.__name__.split('.')[-1].replace('_','-')
        result = json.loads((block_volume.ROOT/'project'/(name+'.json')).read_bytes())
        self.assertEqual(result['sources'],module.hashes())
        return result

    def test_totals(self):
        data = self.read(block_volume)
        self.assertEqual(data,json.loads(json.dumps(block_volume.report())))
        self.assertEqual(data['counts'],dict(axisFit=8,width=7,section=2))
        self.assertAlmostEqual(data['sumLitres']-data['overlap']['litres'],data['unionLitres'])
        self.assertEqual(data['overlap']['pairs'],4)
        self.assertTrue(data['unionLitres']>6*data['pairLitres'])
        self.assertIsNone(data['installedLitres'])

    def test_obstructions(self):
        check = block_volume.obstruction
        box = [3,4,6]
        self.assertEqual(check([4,4,4],box),'width')
        self.assertEqual(check([6,1,6],box),'section')
        self.assertEqual(check([8,1,1],box),'diagonal')
        self.assertEqual(check([6,4,3],box),'axisFit')
        self.assertEqual(check([1,1,7],box),'unknown')

    def test_packing(self):
        data = self.read(block_fit)
        self.assertEqual(data,json.loads(json.dumps(block_fit.report())))
        self.assertEqual(data['smallest']['litres'],data['turned']['litres'])
        self.assertEqual(data['smallest']['mm'],data['turned']['mm'][::-1])
        box = (2,2,2)
        self.assertIsNone(block_fit.pack([box]*3,box,0))
        self.assertIsNotNone(block_fit.pack([box]*2,box,1))
        with self.assertRaises(ValueError):
            block_fit.verify([box]*2,box,[(i,0,(0,0,0)+box) for i in range(2)])

    def test_replay_and_selection(self):
        replay = self.read(pack_motion)
        pose = self.read(pack_pose)
        for n,grid in replay['grids'].items():
            self.assertEqual(set(pose['survey'][n]),{'left-bent'})
            for k in pack_motion.KEYS:
                self.assertEqual(grid['step']['pivot'][k]['any']+grid['standing']['pivot'][k]['any'],0)
                self.assertEqual(grid['recorded']['pivot'][k]['any'],
                                 sum(t[k] for t in grid['byClip'].values()))
                sample = pose['survey'][n]['left-bent']
                self.assertEqual(sample['pivot'][k]['any'],sum(v[k] for v in sample['byMass']))
            self.assertEqual(grid['recorded']['pivot']['turned']['any'],52)
            self.assertEqual(grid['recorded']['turnBox']['pivot']['secondOnly'],0)
            self.assertEqual(sample['pivot']['turned']['any'],3857 if n=='28' else 3939)

    def test_height(self):
        sensitivity = self.read(pack_height)
        for grid in sensitivity['grids'].values():
            for m in pack_motion.MODES:
                self.assertEqual(grid['recorded'][m]['turned']['bottom']['any'],0)
                self.assertGreater(grid['recorded'][m]['smallest']['bottom']['any'],0)
                self.assertGreater(grid['left-bent'][m]['turned']['half']['any'],0)
                self.assertEqual(grid['left-bent'][m]['turned']['bottom']['any'],0)
            for group in grid.values():
                for motion in group.values():
                    for result in motion.values():
                        for entry in result.values():
                            self.assertEqual(entry['any'],result['centre']['any']+entry['new']-entry['cleared'])
                            self.assertLessEqual(entry['new'],entry['newPair'])
