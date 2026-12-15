"""Verify the two rendered layers against the previous region and blue reference boxes."""
import unittest

import numpy as np

from scripts import nine_trim_view as view, test_nine_region_view as prior


def signed_tiles(meshes,grid,scale,offset):
    """Recover oriented unit squares on each rectangle using its triangle winding."""
    origin = grid['originMm']+grid['stepMm']*np.array(grid['offsets'])
    planes = np.zeros((3,*(np.array(grid['dims'])+1)),dtype=int)
    for mesh in meshes:
        points = (prior.vertices(mesh)-offset)/scale
        corners = np.rint((points-origin)/grid['stepMm']).astype(int)
        faces = corners[np.array(mesh['indices']).reshape(-1,6)]
        a,b,c = faces[:,:3].transpose(1,0,2)
        normals = np.cross(b-a,c-a)
        for lo,hi,n in zip(faces.min(axis=1),faces.max(axis=1),normals,strict=True):
            axis = np.argmax(abs(n))
            section = tuple(slice(x,y) if x!=y else int(x) for x,y in zip(lo,hi))
            planes[(axis,*section)] += np.sign(n[axis])
    return planes


class TrimView(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = view.read(view.OUTPUT)
        cls.base = view.read('project/nine-region.json')
        cls.trim = view.read('project/nine-region-trim.json')
        cls.before = view.read('project/nine-region-view.json')
        cls.removed = dict(cls.trim,cells=cls.trim['removedCells'])

    def test_partition(self):
        self.assertEqual(self.report['sources'],view.sources())
        for key in ('dims','originMm','offsets','stepMm'):
            self.assertEqual(self.base[key],self.trim[key])
        original,kept,removed = [set(map(tuple,g['cells'])) for g in
                                 (self.base,self.trim,self.removed)]
        self.assertEqual((len(original),len(kept),len(removed)),(881,725,156))
        self.assertFalse(kept & removed)
        self.assertEqual(kept | removed,original)
        for grid,part in ((self.base,original),(self.trim,kept)):
            self.assertAlmostEqual(grid['perSideL'],len(part)*grid['stepMm']**3/1e6)
        self.assertAlmostEqual(self.base['perSideL']-self.trim['perSideL'],
                               len(removed)*self.base['stepMm']**3/1e6)
        cut = view.partition(self.base,self.trim)
        self.assertEqual(cut['cells'],self.trim['removedCells'])
        self.assertAlmostEqual(cut['perSideL'],self.base['perSideL']-self.trim['perSideL'])

    def test_invalid_partitions(self):
        grid = self.trim
        old = grid['removedCells']
        for defect,change in (
                ('stale grid',dict(offsets=[-24,-12,-11])),
                ('missing',dict(removedCells=old[1:])),
                ('overlap',dict(removedCells=old+grid['cells'][:1])),
                ('duplicate',dict(removedCells=old+old[:1])),
                ('orphan',dict(orphanCells=1)),
                ('volume',dict(perSideL=self.base['perSideL']))):
            with self.subTest(defect=defect), self.assertRaises(ValueError):
                view.partition(self.base,dict(grid,**change))

    def poses(self):
        blue = view.read('project/nine-adjust-view.json')['variants']
        controls = view.read('project/nine-band-adjust.json')['chosen']
        self.assertEqual(set(self.report['variants']),{'short','middle','tall'})
        for shape,poses in self.report['variants'].items():
            self.assertEqual([p['id'] for p in poses],['stand','left-turn','right-turn','hand'])
            for pose,old,ref in zip(poses,self.before['variants'][shape],blue[shape],strict=True):
                self.assertEqual(pose['id'],ref['id'])
                yield shape,pose,old,prior.reference(controls[shape],ref['meshes'])
        reach = view.read('project/nine-adjust-hit.json')['conflict']
        boxes = [m for m in reach['meshes'] if m['group']=='reserve']
        self.assertEqual(self.report['reach']['id'],'adjust-hit')
        yield 'tall',self.report['reach'],self.before['reach'],prior.reference(controls['tall'],boxes)

    def test_registered_layers_and_shared_boundary(self):
        checker = prior.RegionView()
        for shape,pose,old,transform in self.poses():
            with self.subTest(shape=shape,pose=pose['id']):
                self.assertEqual(pose['id'],old['id'])
                for name,grid,color in [('meshes',self.trim,'#14a6a1'),
                                        ('removed',self.removed,'#d57534')]:
                    for mesh in pose[name]:
                        self.assertEqual((mesh['group'],mesh['color']),('reserve',color))
                        vertices = prior.vertices(mesh)
                        self.assertTrue((np.linalg.norm(vertices[:,[0,2]],axis=1)<285).all())
                        self.assertTrue((np.linalg.norm(vertices-[0,162,0],axis=1)<367.5).all())
                    # Check every face against its own mask, including internal
                    # cavities, and signed volume in the recovered hinge frame.
                    checker.check_pair(grid,pose[name],*transform)
                kept,removed,original = [signed_tiles(m,self.base,*transform) for m in
                                          (pose['meshes'],pose['removed'],old['meshes'])]
                joint = (kept!=0)&(removed!=0)
                self.assertEqual(np.count_nonzero(joint),494)
                np.testing.assert_array_equal(kept[joint],-removed[joint])
                self.assertEqual(np.count_nonzero(original),2118)
                np.testing.assert_array_equal(kept+removed,original)


if __name__=='__main__':
    unittest.main()
