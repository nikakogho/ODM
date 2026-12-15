"""Check the conflict directly in the exported scene without replaying a pose."""
import unittest

import numpy as np

from scripts import nine_band_view as study


def vertices(mesh):
    return np.asarray(mesh['positions']).reshape(-1,3)


def overlaps(triangles,low,high):
    """Clip triangle interiors against all six planes of an open box."""
    possible = (triangles.min(axis=1)<high) & (triangles.max(axis=1)>low)
    for triangle in triangles[possible.all(axis=1)]:
        polygon = list(triangle)
        for axis in range(3):
            for sign,limit in ((1,low[axis]),(-1,high[axis])):
                if not polygon:
                    break
                prev = polygon[-1]
                result = []
                for current in polygon:
                    a,b = sign*(prev[axis]-limit),sign*(current[axis]-limit)
                    if (a>0)!=(b>0):
                        result.append(prev+(current-prev)*(a/(a-b)))
                    if b>0:
                        result.append(current)
                    prev = current
                polygon = result
        if polygon:
            centre = np.mean(polygon,axis=0)
            if np.all((low<centre)&(centre<high)):
                return True
    return False


class TriangleCheck(unittest.TestCase):
    def test_interior_without_contained_vertices_or_edges(self):
        low,high = -np.ones(3),np.ones(3)
        face = np.array([[[-6.,-3.,0.],[6.,-3.,0.],[0.,6.,0.]]])
        self.assertTrue(overlaps(face,low,high))
        self.assertFalse(overlaps(face+[0,0,1],low,high))
        # Bounds overlap, but the entire triangle is outside x+y < 2.
        outside = np.array([[[0.,3.,0.],[3.,0.,0.],[3.,3.,0.]]])
        self.assertFalse(overlaps(outside,low,high))


class BandView(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = study.read(study.OUTPUT)
        cls.scene = cls.report['conflict']
        cls.meshes = cls.scene['meshes']
        cls.boxes = sorted((m for m in cls.meshes if m['group']=='reserve'),
                           key=lambda m:vertices(m)[:,0].mean())
        cls.guard = study.read('project/nine-offset-guard.json')
        # Rigid gear diagonals provide an independent display length per mm,
        # even though their boxes rotate with the torso and the pair does not.
        items = study.read('project/nine-boxes.json')['layouts']['flat']['items']
        scales = []
        for item in items:
            name = item['key']+' '+str(item['index'])
            mesh, = [m for m in cls.meshes if m['group']=='gear' and m['name']==name]
            xyz = vertices(mesh)
            diagonal = np.linalg.norm(xyz[:,None]-xyz,axis=2).max()
            scales.append(diagonal/np.linalg.norm(item['mm']))
        cls.scales = scales
        cls.scale = np.median(scales)

    def test_conflict_identity(self):
        self.assertEqual(self.report['sources'],study.sources())
        self.assertEqual(tuple(self.scene[k] for k in ('id','profile','clip','frame')),
                         ('band','tall','01_02',1318))
        self.assertEqual(len(self.meshes),49)
        self.assertEqual(len(self.scales),9)
        self.assertEqual(sum(m['group']=='body' for m in self.meshes),18)
        self.assertEqual([m['name'] for m in self.meshes if m['color']=='#cd452b'],['L thigh band'])
        self.assertTrue(all(m['color']=='#eb722d' for m in self.meshes if m['name']=='R hip'))

    def test_size(self):
        self.assertEqual(len(self.boxes),2)
        np.testing.assert_allclose(self.scales,self.scale,rtol=0,atol=.00002)
        centres = []
        for mesh,ref in zip(self.boxes,self.guard['pair'],strict=True):
            self.assertEqual(mesh['color'],'#e49b25')
            points = vertices(mesh)
            self.assertEqual(np.unique(points,axis=0).shape,(8,3))
            self.assertTrue((np.linalg.norm(points[:,[0,2]],axis=1)<285).all())
            self.assertTrue((np.linalg.norm(points-[0,162,0],axis=1)<367.5).all())
            sizes = np.ptp(points,axis=0)/self.scale
            np.testing.assert_allclose(sizes,2*np.array(ref['halfMm']),atol=.008,rtol=0)
            self.assertAlmostEqual(np.prod(sizes)/1e6,.95,delta=.00015)
            centres.append(points.mean(axis=0)/self.scale)
        displacement = np.diff([r['centerMm'] for r in self.guard['pair']],axis=0)[0]
        np.testing.assert_allclose(centres[1]-centres[0],displacement,atol=.012,rtol=0)

    def test_projected_intersections(self):
        source, = [r for r in self.guard['rows'] if r['shape']=='tall']
        coarse, = [r for r in source['rows'] if r['mesh']==28]
        event = dict(clip=self.scene['clip'],frame=self.scene['frame'],side='L',target='L thigh band')
        depth = coarse['shrinkMm'][coarse['events'].index(event)]
        self.assertGreater(depth,5)
        for side,box in zip(('L','R'),self.boxes,strict=True):
            low,high = vertices(box).min(axis=0),vertices(box).max(axis=0)
            hits = []
            for mesh in self.meshes:
                if mesh['group']=='reserve':
                    continue
                triangles = vertices(mesh)[np.asarray(mesh['indices']).reshape(-1,3)]
                if overlaps(triangles,low,high):
                    hits.append(mesh['name'])
                    # Bracket the archived concentric shrink using the rounded
                    # viewer triangles, independent of the original collision code.
                    inner,outer = (depth-.01)*self.scale,(depth+.01)*self.scale
                    self.assertTrue(overlaps(triangles,low+inner,high-inner))
                    self.assertFalse(overlaps(triangles,low+outer,high-outer))
            self.assertEqual(hits,['L thigh band'] if side=='L' else [])


if __name__=='__main__':
    unittest.main()
