"""Offline controls for shoulder exclusion, named counts and mesh agreement."""
import subprocess
import unittest

from scripts import nine_chest_arm as study


class ChestArm(unittest.TestCase):
    def test_clipping_in_torso_frame(self):
        code = r"""
const assert=require('node:assert/strict');
const {classify}=require('./scripts/nine_chest_arm'), m=require('./desk/rig-model');
for(const s of [m.frame([0,0,0],m.Y),m.frame([2,-7,5],[0,2,1])]){
  const trunk=m.surface('trunk','Body','',[-4,4].map(y=>[-1,1].map(x=>s.point(x,y,0))));
  for(const [x,y,expected] of [[0,0,'11001'],[0,.85,'01101'],[0,2,'00101'],
                               [0,-2,'00011'],[2,0,'00000']]){
    const arm=m.surface('arm','Body','',[y-.1,y+.1].map(h=>[-1,1].map(z=>s.point(x,h,z))));
    const {near,band,above,below,full}=classify(arm,trunk,s,[-.5,.5],[-1,1]);
    assert.equal([near,band,above,below,full].map(Number).join(''),expected);
  }
}
"""
        subprocess.run(['node', '-e', code], cwd=study.ROOT, check=True, timeout=30)

    def test_archive(self):
        report = study.read(study.OUTPUT)
        self.assertEqual(report['sources'], study.sources())
        old = study.read(study.prior.band.OUTPUT)
        for label in study.prior.fit.GROUPS:
            archive = old[{'upright':'standing', 'all':'sequence'}.get(label, label)]
            for subset in ('all', 'apart'):
                part = report[label][subset]
                self.assertEqual(part['n'], archive[subset]['n'])
                for grid, key in (('28', '28'), ('56', '56'), ('both', 'common')):
                    names = archive[subset][key]['byName']
                    for side in study.SIDES:
                        count = names.get('Chest / '+side+' arm', {}).get('lower', 0)
                        self.assertEqual(count, part[grid][side])
                for grid in (*study.GRIDS, 'either', 'both'):
                    g = part[grid]
                    self.assertEqual(g['sides'], g['L']+g['R'])
                    self.assertLessEqual(g['drawings'], g['scenes'])
                    self.assertLessEqual(g['scenes'], g['sides'])
                    self.assertLessEqual(g['scenes'], part['harnessScenes'])
                    self.assertLessEqual(g['atColumns']['sides'], g['atBand']['sides'])
                    self.assertEqual(g['sides'], g['atColumns']['sides']+g['clearAtColumns']['sides'])
                    self.assertEqual(g['clearAtColumns']['sides'], sum(g[k]['sides'] for k in
                                     ('aboveOnly', 'otherOutside', 'noTrunkCrossing')))
                self.assertEqual(part['either']['atColumnsBothGrids']['sides'],
                                 sum(part[k]['atColumns']['sides'] for k in study.GRIDS)
                                 - part['either']['atColumns']['sides'])
        self.assertIsNone(report['fitVerified'])
        self.assertIsNone(report['loadedMotion'])

    def test_crossing_counts(self):
        d = study.read(study.OUTPUT)
        self.assertEqual(study.count({(0, 0, 'L'), (0, 0, 'R'), (0, 1, 'R')}),
                         dict(sides=3, scenes=2, drawings=1, L=1, R=2))
        self.assertEqual([d[k]['all']['either']['scenes'] for k in ('upright','step','turn')], [1,0,33])
        hits = d['all']['all']['either']
        self.assertEqual((hits['sides'], hits['scenes'], hits['drawings']), (35,34,11))
        self.assertEqual(hits['atColumns'], dict(sides=8, scenes=8, drawings=5, L=0, R=8))
        self.assertEqual(hits['atColumnsBothGrids']['sides'], 5)
        self.assertEqual(hits['atBand']['sides'], 35)


if __name__ == '__main__':
    unittest.main()
