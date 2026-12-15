"""Test the joined virtual grid, orientation guard, and edge-specific replay comparisons."""
import json
import subprocess
import unittest

import numpy as np

from scripts import panel_waist as study


class PanelWaist(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.rows = {r['id']:r for r in cls.data['drawings']}

    def test_reproduction(self):
        self.assertEqual(self.data,study.report())
        self.assertEqual(len(self.rows),13)
        self.assertEqual((self.data['wearerKg'], self.data['gearKg']), (120,30))
        for k in ('fitVerified','materialStrain','chestOverlapVerified'):
            self.assertIsNone(self.data[k])

    def test_topology(self):
        command = """
        const curve=require('./desk/belt-curve'), model=require('./desk/rig-model');
        const {height}=require('./project/belt-joint'), {profiles}=require('./project/rig-profiles');
        const panels=profiles.flatMap(p=>curve.build(p,model.standing(),curve.reference(p,28),height,28)
          .panels.filter(v=>v.family==='upper').map(q=>q.indices));
        process.stdout.write(JSON.stringify(panels));"""
        panels = json.loads(subprocess.check_output(['node','-e',command], cwd=study.ROOT,timeout=30))
        self.assertEqual(panels,[study.FACES.ravel().tolist()]*52)
        self.assertEqual(len(set(study.RIM)),24)
        self.assertEqual(len(study.I),252)

    def test_join_and_fold(self):
        p = np.array([[i,j,0.] for j in range(9) for i in range(5)])
        q = p.copy()
        q[:5,2] = np.arange(5)*.5
        fixed = study.join(p,q)
        np.testing.assert_array_equal(fixed[:5],q[:5])
        np.testing.assert_array_equal(fixed[40:]-p[40:],q[:5]-p[:5])
        self.assertGreater(study.fold_check(fixed,p),.85)
        folded = p.copy()
        folded[22,0] += 2
        with self.assertRaisesRegex(ValueError,'Reversed'):
            study.fold_check(folded,p)
        # Two wraps maintain local triangle orientation but cross at the rim.
        angle = p[:,1]*np.pi/3
        wrapped = np.stack(((p[:,0]+1)*np.cos(angle),(p[:,0]+1)*np.sin(angle),p[:,2]),axis=1)
        with self.assertRaisesRegex(ValueError,'boundary'):
            study.fold_check(wrapped,p)

    def test_both_grids(self):
        self.assertEqual([(c['layout'],c['dt']) for c in self.data['cases']],
                         [(k,dt) for k in ('prior','lower') for dt in (.0005,.00025)])
        for i,c in enumerate(self.data['cases']):
            self.assertEqual(c['after']['bothBetter'],11)
            self.assertEqual(c['after']['eitherWorse'],1)
            self.assertAlmostEqual(c['after']['upright']['worst'],10.107285,places=5)
            for key,d in self.rows.items():
                a,b = [d[k]['runs'][i]['after'] for k in study.ends.KINDS]
                for s in ('upright','moving'):
                    sign = int(b[s]-a[s]>1e-6)-int(a[s]-b[s]>1e-6)
                    self.assertEqual(sign, {'middle':0,'chest-broad':1}.get(key,-1))
                for k in study.ends.KINDS:
                    self.assertGreater(d[k]['minCosine'],.96)
                    r = d[k]['runs'][i]
                    self.assertAlmostEqual(r['before']['moving'],r['after']['moving'],places=8)
                    self.assertLess(abs(r['after']['moving']-d[k]['runs'][i^1]['after']['moving']),.0001)
                    for phase in ('before','after'):
                        edges = r[phase+'Edges']
                        self.assertAlmostEqual(edges['movingAlong'],r[phase]['moving'])
                        self.assertGreater(edges['movingAlong']-edges['movingAcross'],1.2)
                        _,u,v = edges['movingEdge']
                        self.assertEqual(abs(u-v),5)
        hip = self.rows['hip-broad']['separate']['runs'][1]
        self.assertAlmostEqual(hip['after']['upright'],10.107285,places=5)
        self.assertAlmostEqual(hip['before']['upright'],5.057749,places=5)
        self.assertGreater(min(hip['afterEdges']['uprightEdge'][1:]),39)
        self.assertGreater(abs(hip['afterEdges']['movingAcross']-hip['beforeEdges']['movingAcross']),.2)
