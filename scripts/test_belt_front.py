import json
import unittest
from scripts import band_order, belt_front, front_motion, front_poses


class FrontStudy(unittest.TestCase):
    def read(self,module):
        name = module.__name__.split('.')[-1].replace('_','-')
        report = json.loads((front_motion.ROOT/'project'/(name+'.json')).read_bytes())
        self.assertEqual(report['sources'],module.hashes())
        return report

    def test_bands_are_distinct_from_panel_intersections(self):
        result = self.read(band_order)
        for n,count in [('28',3),('56',2)]:
            row = result['grids'][n]['direct']
            self.assertEqual(row['n'],5428)
            self.assertEqual(row['count']['waist'],3)
            self.assertEqual(row['withWaist']['bands'],count)
            self.assertEqual(row['count']['first'],21)
            self.assertEqual(row['withWaist']['first'],3)
        self.assertEqual(result['sampling']['direct']['waist']['changed'],0)

    def test_upper_rim_screen(self):
        data = self.read(belt_front)
        for grid in data['grids'].values():
            self.assertEqual([grid[k]['count']['waist'] for k in ('0','4.5','9','13.5','18')],[3,2,1,0,0])
            self.assertEqual(grid['13.5']['count']['first'],1)
            self.assertFalse(any(grid['18']['count'].values()))

    def test_new_pair_on_previously_flagged_drawing(self):
        a = dict(path=1,edge=2,pathAll=3,edgeAll=4,hits=['arm'])
        b = {**a,'hits':['belt']}
        result = front_motion.paired([{'0':a,'1':b}],'1','0')
        self.assertEqual(result['added'],1)
        self.assertEqual(result['newlyFlagged'],0)
        self.assertEqual(result['removed'],1)
        self.assertEqual(result['lost'],{'arm':1})

    def test_replay(self):
        result = self.read(front_motion)
        for n,grid in result['grids'].items():
            for key in ('13.5','18'):
                self.assertEqual(grid['step'][key]['newlyClear'],3)
                self.assertEqual(grid['recorded'][key]['anyHit'],29)
                self.assertEqual(grid['standing'][key]['anyHit'],89 if n=='28' else 90)
                for row in grid.values():
                    self.assertEqual(row[key]['added'],0)
                    self.assertEqual(row[key]['edge']['worse'],0)

    def test_challenge(self):
        result = self.read(front_poses)
        for k,entry in result['paired'].items():
            self.assertLessEqual(entry['modelsWithSameNew'],entry['modelsWithAnyNew'])
            self.assertLessEqual(entry['newAtBoth'],entry['newAtEither'])
            for n,grid in result['grids'].items():
                self.assertEqual(set(grid),set(front_poses.run.POSES))
                self.assertEqual([grid[pose][k]['anyHit'] for pose in front_poses.run.POSES],
                                 [2,2,14] if k=='0' else [0,0,14])
                self.assertEqual(entry['newAtEither'],0)
                for row in grid.values():
                    self.assertEqual(row[k]['anyHit']-row['0']['anyHit'],
                                     row[k]['newlyFlagged']-row[k]['newlyClear'])
