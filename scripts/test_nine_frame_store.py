"""Independent rigid-distance and drawing-registration checks for inert storage."""
from itertools import product
from math import cos, sin
import unittest

import numpy as np

from scripts import frame_fit, nine_frame_store as study


VARIANTS = ('sides','front-compact','front-wide','rear-compact','rear-wide')


def distances(segments, centres, sizes):
    """Minimize squared distance to the closed box along each finite span.

    Bisect the monotone derivative instead of partitioning at box planes.
    This also handles flat minima, intersections and closest endpoints.
    """
    a = segments[:,0,None,:]-centres
    v = segments[:,1,None,:]-segments[:,0,None,:]
    h = sizes/2
    low, high = np.zeros_like(a[:,:,:1]),np.ones_like(a[:,:,:1])
    for _ in range(48):
        mid = (low+high)*.5
        point = a+mid*v
        slope = ((point-np.clip(point,-h,h))*v).sum(axis=2,keepdims=True)
        low = np.where(slope<0,mid,low)
        high = np.where(slope<0,high,mid)
    point = a+high*v
    return np.linalg.norm(point-np.clip(point,-h,h),axis=2)


def rotation(angle):
    c,s = cos(angle),sin(angle)
    return np.array([[1.,0.,0.],[0.,c,s],[0.,-s,c]])


class Bisection(unittest.TestCase):
    def test_endpoint_intersection_and_degenerate_span(self):
        spans = np.array([[[-2.,0.,0.],[2.,0.,0.]], [[1.,4.,5.],[1.,10.,5.]],
                          [[-1.,-2.,-1.],[-1.,-2.,-1.]], [[-3.,2.,1.],[3.,2.,1.]]])
        box = np.array([[0.,0.,0.]])
        size = np.array([[2.,2.,2.]])
        for order in (spans,spans[:,::-1,:]):
            result = distances(order,box,size)
            np.testing.assert_allclose(result[:,0],[0.,5.,1.,1.],rtol=0,atol=1e-10)

    def test_signed_axes_and_closed_boundary(self):
        box = dict(center=[2.,3.,4.],half=[2.,3.,1.],axes=[[0,1,0],[-1,0,0],[0,0,1]])
        boxes = study.convert([box],np.array([4.,6.,8.]),2.)
        self.assertEqual(boxes,[dict(centreMm=[0.,0.,0.],sizeMm=[12.,8.,4.])])
        spans = np.array([[[16.,-8.,0.],[16.,8.,0.]], [[16.01,-8.,0.],[16.01,8.,0.]]])
        result = study.compare(spans,boxes)
        self.assertEqual((result['hits'],result['spaceMm']),(1,0.))
        for bad in (rotation(.03),np.ones((3,3))):
            with self.assertRaises(ValueError):
                study.convert([dict(box,axes=bad)],np.zeros(3),1.)


class FrameStorage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.frames = cls.data['frames']
        cls.old = study.read('project/nine-reserve.json')
        cls.layouts = {(r['shape'],r['variant']):r for r in study.read('project/nine-place.json')['rows']}
        cls.profiles = {p['id']:p for p in study.read('project/rig-profiles.json')['profiles']}
        cls.runs = {}
        for key in ('nine-row-gap','nine-row-heavy-gap','nine-tall-gap'):
            d = study.read('project/'+key+'.json')
            for r in d['rows']:
                if r['case']=='revised':
                    kg = r.get('kg',d.get('kg'))
                    cls.runs[d['shape'],kg,r['dt']] = r

    def test_scope_and_coverage(self):
        self.assertEqual(self.data['sources'],study.sources())
        self.assertEqual(self.data['radiusMm'],10)
        self.assertIsNone(self.data['physicalFit'])
        self.assertIsNone(self.data['loadedClearance'])
        self.assertIsNone(self.data['loadedMotion'])
        self.assertIsNone(self.data['installation'])
        self.assertEqual(self.data['reserveL'],self.old['reserveL'])
        self.assertCountEqual([(f['shape'],f['kg']) for f in self.frames],
                              product(('short','tall'),(60,120)))
        for f in self.frames:
            self.assertEqual([p['variant'] for p in f['placements']],list(VARIANTS))
            self.assertCountEqual([r['dt'] for r in f['runs']],(.00025,.0005))
            for r in f['runs']:
                old = self.runs[f['shape'],f['kg'],r['dt']]
                for k in ('rawHash','rangeRad','endS','stop','stage'):
                    self.assertEqual(r[k],old[k])
                if (f['shape'],f['kg'])==('tall',120):
                    self.assertEqual((r['endS'],r['stop']),(22.,'No unique final equilibrium'))

    def test_drawing_controls_and_volume(self):
        for frame in self.frames:
            shape = frame['shape']
            profile = self.profiles[shape]
            old, = [r for r in self.old['rows'] if r['shape']==shape]
            self.assertEqual(frame['statureMm'],profile['stature'])
            self.assertEqual(frame['planeMm'],old['planeMm'])
            mm = profile['stature']/640
            depth = max(profile[k] for k in ('waistDepth','hipDepth','chestDepth'))/2
            origin = np.array([0.,57*mm,0.])
            np.testing.assert_allclose(frame['originMm'],origin,rtol=0,atol=1e-9)
            for p in frame['placements']:
                variant = p['variant']
                centres = np.array([b['centreMm'] for b in p['boxes']])
                sizes = np.array([b['sizeMm'] for b in p['boxes']])
                published = self.layouts[shape,variant]
                np.testing.assert_allclose(centres+origin,published['centresMm'],rtol=0,atol=1e-9)
                for size,box in zip(sizes,published['boxes'],strict=True):
                    projected = 2*mm*(np.array(box['half'])@np.abs(box['axes']))
                    np.testing.assert_allclose(size,projected,atol=1e-9,rtol=0)
                self.assertTrue(np.all(sizes>0))
                self.assertAlmostEqual(np.prod(sizes,axis=1).sum()/1e6,self.old['reserveL'],places=10)
                if variant=='sides':
                    expected = np.array(old['centresMm'])-origin
                    dims = np.full((2,3),self.old['sideMm'])
                else:
                    edge = (self.old['reserveL']*1e6)**(1/3)
                    dims = edge*np.array([[2.,1.,.5] if variant.endswith('wide') else [1.,1.,1.]])
                    sign = 1 if variant.startswith('front') else -1
                    expected = np.array([[0.,5*mm,sign*(depth+10*mm+dims[0,2]/2)]])
                np.testing.assert_allclose(sizes,dims,atol=1e-9,rtol=0)
                np.testing.assert_allclose(centres,expected,atol=1e-9,rtol=0)

    def test_frame_registration_against_earlier_witnesses(self):
        items = study.read('project/nine-boxes.json')['layouts']['flat']['items']
        sizes = np.array([b['mm'] for b in items])
        for f in self.frames:
            segments = np.array(f['segmentsMm'])
            self.assertLess(f['controlErrorMm'],1e-8)
            self.assertEqual(segments.shape,(16,2,3))
            R = np.array(f['rotation'])
            np.testing.assert_allclose(R,frame_fit.registration(f['kg'])[0],rtol=0,atol=1e-10)
            np.testing.assert_allclose(R@R.T,np.eye(3),rtol=0,atol=1e-10)
            self.assertAlmostEqual(np.linalg.det(R),1)
            # Recover the earlier upper-frame boxes from their flat LDB layout.
            centres = np.array([b['centre'] for b in items],dtype=float)
            centres[:,2] -= f['planeMm']
            centres[4:7,1] += 153.
            centres[7:,1] -= 155.4
            centres[4:,2] += 10.
            for r in f['runs']:
                prior = self.runs[f['shape'],f['kg'],r['dt']]['witness']
                moved = segments@R.T@rotation(prior['angleRad'])
                gaps = distances(moved,centres,sizes)
                self.assertAlmostEqual(gaps.min(),prior['minBoxMm'],places=7)
                self.assertAlmostEqual(gaps[prior['span'],prior['box']],prior['minBoxMm'],places=7)

    def test_segment_witness_and_pelvis_invariance(self):
        for frame in self.frames:
            segments = np.array(frame['segmentsMm'])
            for p in frame['placements']:
                centres = np.array([b['centreMm'] for b in p['boxes']])
                sizes = np.array([b['sizeMm'] for b in p['boxes']])
                gaps = distances(segments,centres,sizes)
                self.assertEqual(gaps.size,p['pairs'])
                self.assertAlmostEqual(gaps.min(),p['minMm'],places=7)
                self.assertEqual(int((gaps<=10.).sum()),p['hits'])
                hits = np.argwhere(gaps<=10.).tolist()
                self.assertEqual(hits,[[0,0],[8,0]] if p['variant']=='rear-wide' else [])
                self.assertAlmostEqual(p['spaceMm'],gaps.min()-10.,places=7)
                a,z = segments[p['span']]
                i,t = p['box'],p['fraction']
                self.assertTrue(0<=t<=1)
                point = (1-t)*a+t*z-centres[i]
                offset = point-np.clip(point,-sizes[i]/2,sizes[i]/2)
                self.assertAlmostEqual(np.linalg.norm(offset),gaps.min(),places=7)
                # Frame and storage occupy the same lower rigid body. Express
                # both in a pitched view, then resolve in the moving box axes.
                for angle in frame['runs'][0]['rangeRad']:
                    axes = np.array(frame['rotation']).T@rotation(angle)
                    posed = segments@axes+[11.,-40.,7.]
                    origins = centres@axes+[11.,-40.,7.]
                    measured = distances(posed@axes.T,origins@axes.T,sizes)
                    np.testing.assert_allclose(measured,gaps,rtol=0,atol=1e-9)


if __name__=='__main__':
    unittest.main()
