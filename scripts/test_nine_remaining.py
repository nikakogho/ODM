"""Offline checks for drawing-level failure attribution."""
import subprocess
import unittest

from scripts import nine_remaining as study


class Remaining(unittest.TestCase):
    def test_height_and_shared_face(self):
        code = r"""
const assert=require('node:assert/strict');
const m=require('./desk/rig-model'), {nearby}=require('./scripts/nine_remaining');
function yz(name,y,x=0){
  return m.surface(name,'Body','',[y-.25,y+.25].map(h=>[-1,1].map(z=>[x,h,z])));
}
const limb=m.surface('arm','Body','',[-3,0,3].map(y=>[-1,1].map(x=>[x,y,0])));
const groups=nearby(limb,yz('Waist',1),[yz('Trunk',1),yz('Pelvis',-1),yz('Leg',1,3)]);
assert.deepEqual(groups,{whole:['Trunk','Pelvis'],local:['Trunk'],shared:['Trunk']});
assert.throws(()=>nearby(limb,yz('Waist',1,3),[]),/Missing named/);
"""
        subprocess.run(['node','-e',code],cwd=study.ROOT,check=True,timeout=30)

    def test_distinct_drawings_and_concurrent_poses(self):
        def scene(pair=None, overlap=False):
            after = dict(harness=[pair] if pair else [], equipment=[])
            return dict(after=after, thighs=overlap)
        w = scene('Waist / L forearm')
        h = scene('L hip / L thumb')
        t = scene('L thigh band / R thigh',True)
        data = study.masks([{'28':[w,h], '56':[w,scene()]},
                            {'28':[w,scene()], '56':[t,scene()]}],range(2))
        self.assertEqual(data[1,0]['state'],'disagree')
        self.assertFalse(data[1,0]['common'])
        counts = study.section(data)
        self.assertEqual(counts['both'],dict(scenes=2,drawings=2))
        self.assertEqual(counts['areas']['drawings']['waist'],dict(total=2,alone=0,concurrent=2))
        self.assertEqual(counts['areas']['scenes']['waist'],dict(total=2,alone=1,concurrent=1))
        with self.assertRaises(ValueError):
            study.classify('Unknown / L arm')

    def test_pinned_recovery(self):
        data = study.read(study.OUTPUT)
        self.assertEqual(study.sources(),data['sources'])
        old = study.read(study.dip.OUTPUT)
        for label in study.dip.prior.fit.GROUPS:
            part = data[label]['all']
            for k,grid in [('flagged','either'), ('both','both')]:
                prior = old[label]['combined'][grid]
                self.assertEqual(part[k],dict(scenes=prior['after'],drawings=prior['drawings']['after']))
            self.assertEqual({k:v['scenes'] for k,v in part['named'].items()},
                             {k:v['after'] for k,v in old[label]['combined']['either']['byName'].items()
                              if v['after']})
            for k in ('sample','flagged'):
                self.assertEqual(part[k]['scenes'],sum(data[label][s][k]['scenes']
                                                        for s in ('apart','overlap','disagree')))
            for group in ('areas','classes'):
                for unit in ('scenes','drawings'):
                    counts = part[group][unit]
                    self.assertEqual(sum(counts['patterns'].values()),part['flagged'][unit])
                    for name in set(counts)-{'patterns','any'}:
                        total = sum(n for key,n in counts['patterns'].items() if name in key.split('+'))
                        self.assertEqual(counts[name]['total'],total)
                        self.assertEqual(total,counts[name]['alone']+counts[name]['concurrent'])
        self.assertEqual(data['all']['all']['flagged'],dict(scenes=55,drawings=21))
        self.assertIsNone(data['fitVerified'])
        self.assertIsNone(data['loadedMotion'])

    def test_context(self):
        part = study.read(study.OUTPUT)['all']
        for name,row in part['context'].items():
            self.assertEqual(row['flagged']['drawings'],part['all']['classes']['drawings'][name]['total'])
            self.assertEqual(row['flagged']['scenes'],part['all']['classes']['scenes'][name]['total'])
            for label in ('whole','local','shared'):
                self.assertEqual(row[label]['either']['pairScenes']+row[label]['absent']['pairScenes'],
                                 row['flagged']['pairScenes'])
            for unit in ('scenes','drawings','pairScenes'):
                for label in ('either','both'):
                    self.assertLessEqual(row['shared'][label][unit],row['local'][label][unit])
                    self.assertLessEqual(row['local'][label][unit],row['whole'][label][unit])


if __name__ == '__main__':
    unittest.main()
