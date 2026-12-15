"""Recover the region boundary from the display meshes and the earlier blue controls."""
from itertools import product
import unittest

import numpy as np

from scripts import nine_region_view as view


def vertices(mesh):
    return np.asarray(mesh['positions']).reshape(-1,3)


def reference(pair,boxes):
    # Every archived scene has its own uniform scale and translation. The blue
    # controls share the hinge and remove the need for recordings or camera code.
    observed = np.array([vertices(m).mean(axis=0) for m in boxes])
    original = np.array([v['centerMm'] for v in pair])
    scale = np.ptp(observed[:,0])/np.ptp(original[:,0])
    offset = (observed-scale*original).mean(axis=0)
    np.testing.assert_allclose(original*scale+offset,observed,atol=.001,rtol=0)
    return scale,offset


class RegionView(unittest.TestCase):
    def check_pair(self,grid,pair,scale=1.,offset=0.):
        self.assertEqual(len(pair),2)
        dims = grid['dims']
        step = grid['stepMm']
        origin = grid['originMm']+step*np.array(grid['offsets'])
        self.assertEqual(0,origin[0]+step*dims[0]/2)
        occupancy = np.zeros(dims,dtype=int)
        occupancy[tuple(np.array(grid['cells']).T)] = 1
        self.assertEqual(occupancy.sum(),len(grid['cells']))
        self.assertFalse(occupancy[dims[0]//2:].any())
        occupancy += occupancy[::-1].copy()
        # Signed first differences identify every exposed unit face, including
        # internal cavities. A shared midplane is interior to the combined pair.
        expected,actual = [],[]
        for axis in range(3):
            pad = [(1,1) if k==axis else (0,0) for k in range(3)]
            expected.append(-np.diff(np.pad(occupancy,pad),axis=axis))
            actual.append(np.zeros_like(expected[-1]))
        for side,mesh in enumerate(pair):
            mm = (vertices(mesh)-offset)/scale
            coords = np.rint((mm-origin)/step).astype(int)
            np.testing.assert_allclose(mm,origin+coords*step,atol=.006,rtol=0)
            self.assertTrue(np.all((coords>=0)&(coords<=dims)))
            self.assertTrue(np.all((2*side-1)*(coords[:,0]-dims[0]//2)>=0))
            indices = np.array(mesh['indices']).reshape(-1,3)
            np.testing.assert_array_equal(np.unique(indices),np.arange(len(mm)))
            a,b,c = coords[indices].transpose(1,0,2)
            cross = np.cross(b-a,c-a)
            self.assertTrue(np.all(np.count_nonzero(cross,axis=1)==1))
            normals = np.array(mesh['normals']).reshape(-1,3)
            self.assertEqual(mm.shape,normals.shape)
            for idx in indices.T:
                np.testing.assert_array_equal(normals[idx],np.sign(cross))
            # Each pair of triangles must split exactly one rectangle along
            # its diagonal. Cover unit squares with no omissions or overlap.
            faces = coords[indices].reshape(-1,6,3)
            low,high = faces.min(axis=1),faces.max(axis=1)
            self.assertTrue(np.all(np.count_nonzero(high-low,axis=1)==2))
            self.assertTrue(np.all((faces==low[:,None])|(faces==high[:,None])))
            np.testing.assert_array_equal(cross[::2],cross[1::2])
            for lo,hi,n,face in zip(low,high,cross[::2],faces,strict=True):
                axis = int(np.argmax(hi==lo))
                self.assertNotEqual(n[axis],0)
                shared = set(map(tuple,face[:3])) & set(map(tuple,face[3:]))
                self.assertEqual(len(shared),2)
                self.assertEqual(tuple(np.sum(list(shared),axis=0)),tuple(lo+hi))
                section = tuple(int(i) if i==j else slice(i,j) for i,j in zip(lo,hi))
                self.assertFalse(actual[axis][section].any())
                actual[axis][section] = np.sign(n[axis])
            # Closing the open seam at x=0 would contribute zero to this sum.
            a,b,c = mm[indices].transpose(1,0,2)
            litres = np.sum(a*np.cross(b,c))/6e6
            self.assertAlmostEqual(litres,step**3*len(grid['cells'])/1e6,delta=.0005)
        for measured,wanted in zip(actual,expected,strict=True):
            np.testing.assert_array_equal(measured,wanted)

    def test_cavity_and_shared_seam(self):
        cells = [list(p) for p in product(range(3),repeat=3) if p!=(1,1,1)]
        grid = dict(dims=[6,3,3],originMm=[0.,-25.,2.],offsets=[-3,-1,-1],stepMm=10.,cells=cells)
        self.check_pair(grid,view.surfaces(grid))

    def test_solid_prism_merges_tiles(self):
        cells = [list(p) for p in product(range(2),range(3),range(4))]
        grid = dict(dims=[6,3,4],originMm=[0.,-25.,2.],offsets=[-3,-1,-2],stepMm=10.,cells=cells)
        meshes = view.surfaces(grid)
        self.check_pair(grid,meshes)
        for mesh in meshes:
            self.assertEqual(len(mesh['indices']),36)
        for bad in ([],cells+[cells[0]],[[3,0,0]],[[0,-1,0]],[[0,0,4]]):
            with self.assertRaises(ValueError):
                view.surfaces(dict(grid,cells=bad))

    def test_archived_overlays(self):
        report = view.read(view.OUTPUT)
        self.assertEqual(report['sources'],view.sources())
        grid = view.read('project/nine-region.json')
        self.assertAlmostEqual(grid['perSideL'],len(grid['cells'])*grid['stepMm']**3/1e6)
        poses = view.read('project/nine-adjust-view.json')['variants']
        reach = view.read('project/nine-adjust-hit.json')['conflict']
        chosen = view.read('project/nine-band-adjust.json')['chosen']
        self.assertEqual(set(report['variants']),{'short','middle','tall'})
        self.assertEqual(report['reach']['id'],'adjust-hit')
        for shape,variants in report['variants'].items():
            self.assertEqual([p['id'] for p in variants],['stand','left-turn','right-turn','hand'])
            extra = shape=='tall'
            for variant,control in zip(variants+([report['reach']] if extra else []),
                                       poses[shape]+([reach] if extra else []),strict=True):
                with self.subTest(shape=shape,pose=variant['id']):
                    self.assertEqual(variant['id'],control['id'])
                    boxes = [m for m in control['meshes'] if m['group']=='reserve']
                    transform = reference(chosen[shape],boxes)
                    for mesh in variant['meshes']:
                        self.assertEqual((mesh['group'],mesh['color']),('reserve','#14a6a1'))
                        p = vertices(mesh)
                        self.assertTrue((np.linalg.norm(p[:,[0,2]],axis=1)<285).all())
                        self.assertTrue((np.linalg.norm(p-[0,162,0],axis=1)<367.5).all())
                    self.check_pair(grid,variant['meshes'],*transform)


if __name__=='__main__':
    unittest.main()
