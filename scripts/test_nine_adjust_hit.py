"""Check the rounded hand scene using triangle clipping, independently of the source solver."""
import unittest

import numpy as np

from scripts import nine_adjust_hit as study
from scripts.test_nine_band_view import overlaps, vertices


class HandHit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = study.read(study.OUTPUT)
        cls.scene = cls.report['conflict']
        cls.meshes = cls.scene['meshes']
        cls.boxes = sorted((m for m in cls.meshes if m['group']=='reserve'),
                           key=lambda m:vertices(m)[:,0].mean())
        cls.record = study.read(study.replay.OUTPUT)
        items = study.read('project/nine-boxes.json')['layouts']['flat']['items']
        cls.scales = []
        for item in items:
            name = item['key']+' '+str(item['index'])
            mesh, = [m for m in cls.meshes if m['group']=='gear' and m['name']==name]
            pts = vertices(mesh)
            cls.scales.append(np.linalg.norm(pts[:,None]-pts,axis=2).max()/np.linalg.norm(item['mm']))
        cls.scale = np.median(cls.scales)

    def test_scene(self):
        self.assertEqual(self.report['sources'],study.sources())
        self.assertEqual(tuple(self.scene[k] for k in ('id','profile','clip','frame')),
                         ('adjust-hit','tall','01_04',3817))
        self.assertEqual(len(self.meshes),49)
        self.assertEqual(sum(m['group']=='gear' for m in self.meshes),9)
        self.assertEqual([m['name'] for m in self.meshes if m['color']=='#cd452b'],['L hand'])
        for mesh in self.meshes:
            p = vertices(mesh)
            self.assertTrue((np.linalg.norm(p[:,[0,2]],axis=1)<285).all())
            self.assertTrue((np.linalg.norm(p-[0,162,0],axis=1)<367.5).all())

    def test_size_and_placement(self):
        self.assertEqual(len(self.boxes),2)
        np.testing.assert_allclose(self.scales,self.scale,rtol=0,atol=.00002)
        pair = self.record['chosen']['tall']
        observed = []
        for box,ref in zip(self.boxes,pair,strict=True):
            self.assertEqual(box['color'],'#497dde')
            pts = vertices(box)
            self.assertEqual(np.unique(pts,axis=0).shape,(8,3))
            np.testing.assert_allclose(np.ptp(pts,axis=0)/self.scale,np.array(ref['halfMm'])*2,
                                       atol=.008,rtol=0)
            observed.append(pts.mean(axis=0)/self.scale)
        expected = np.diff([r['centerMm'] for r in pair],axis=0)
        np.testing.assert_allclose(np.diff(observed,axis=0),expected,atol=.012,rtol=0)

    def test_triangle_crossing(self):
        events = {r['shape']:e for r in self.record['rows'] for e in r['events']
                  if (e['clip'],e['frame'])==('01_04',3817)}
        self.assertEqual(set(events),{'middle','tall'})
        for key in ('coarse','fine'):
            self.assertGreater(events['tall'][key]['hits']['L / L hand'],
                               events['middle'][key]['hits']['L / L hand'])
        shrink = events['tall']['coarse']['hits']['L / L hand']
        self.assertAlmostEqual(shrink,.367703)
        for i,box in enumerate(self.boxes):
            low,high = vertices(box).min(axis=0),vertices(box).max(axis=0)
            hits = []
            for mesh in self.meshes:
                if mesh['group']=='reserve':
                    continue
                p = vertices(mesh)
                faces = p[np.array(mesh['indices']).reshape(-1,3)]
                if overlaps(faces,low,high):
                    hits.append(mesh['name'])
                    # The facet cuts a corner despite all vertices being outside.
                    self.assertFalse(np.any(np.all((low<p)&(p<high),axis=1)))
                    inner,outer = (shrink-.01)*self.scale,(shrink+.01)*self.scale
                    self.assertTrue(overlaps(faces,low+inner,high-inner))
                    self.assertFalse(overlaps(faces,low+outer,high-outer))
            self.assertEqual(hits,['L hand'] if i==0 else [])


if __name__=='__main__':
    unittest.main()
