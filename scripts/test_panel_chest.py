"""Synthetic controls for the three distinct chest-band measurements."""
import unittest

import numpy as np

from scripts import panel_chest as study


class PanelChest(unittest.TestCase):
    def test_triangle_features(self):
        triangle = np.array([[[0.,0.,0.],[2.,0.,0.],[0.,2.,0.]]])
        points = np.array([[.2,.3,2.],[1.,-1.,0.],[-3.,-4.,0.],[1.,1.,0.],[2.,2.,0.]])
        expected = [2.,1.,5.,0.,np.sqrt(2)]
        for faces in (triangle,triangle[:,::-1]):
            np.testing.assert_allclose(study.distances(points,faces),expected,atol=1e-12,rtol=0)
        with self.assertRaisesRegex(ValueError,'Degenerate'):
            study.distances(points,np.zeros_like(triangle))

    def test_band_projection(self):
        # A diamond prism has flat rims and a shared diagonal on each side.
        rim = np.array([[0.,0.,1.],[1.,0.,0.],[0.,0.,-1.],[-1.,0.,0.]])
        points = np.array([[0.,1.,2.],[.25,1.,.25],[-.5,1.,.5],[1.,3.,0.],[1.,-1.,0.]])
        vertices = np.vstack([rim,rim+[0,2,0]])
        faces = np.array([f for i in range(4) for j in [(i+1)%4]
                          for f in [[i,j,i+4],[i+4,j,j+4]]])
        triangles = vertices[faces]
        scale = study.ray_scale(points,triangles)
        np.testing.assert_allclose(scale[:3],[.5,2.,1.],atol=1e-12,rtol=0)
        self.assertTrue(np.all(np.isinf(scale[3:])))
        np.testing.assert_allclose(study.rim_height(points,rim),0.,atol=1e-12)
        sloped = rim.copy()
        sloped[1,1] = 4.
        self.assertAlmostEqual(study.rim_height(points,sloped)[1],2.)
        np.testing.assert_allclose(study.distances(points,triangles),[1.,.5/np.sqrt(2),0.,1.,1.],atol=1e-12)

    def test_paired_evidence(self):
        result = study.read(study.OUTPUT)
        self.assertEqual(result['sources'],study.sources())
        self.assertEqual((result['drawings'],result['pointsPerDrawing']),(64,20))
        self.assertIsNone(result['motionVerified'])
        self.assertIsNone(result['fitVerified'])
        for mesh in study.MESHES:
            a,b,c = [result['cases'][mesh][k] for k in study.KINDS]
            self.assertEqual([r['allInHeight'] for r in (a,b,c)],[64,61,64])
            self.assertEqual(b['abovePoints'],60)
            self.assertAlmostEqual(b['minUpperMm'],-6.34488,places=4)
            self.assertGreater(c['minLowerMm'],15.)
            self.assertGreater(c['minUpperMm'],6.)
            self.assertGreater(c['worstMm'],5.)
            self.assertLess(c['worstMm'],b['worstMm'])
            self.assertEqual((c['noCrossPanels'],c['noCrossSides']['outside']),(16,16))
            for r in (a,b,c):
                self.assertEqual(sum(r['noCrossSides'].values()),r['noCrossPanels'])
                self.assertLessEqual(r['beyond'],r['anyCross'])
            paired = result['paired'][mesh]
            self.assertEqual(paired['closer']+paired['farther'],64)
            self.assertEqual(paired['addedBeyond']-paired['removedBeyond'],c['beyond']-b['beyond'])
        original = result['cases']['standard']
        self.assertEqual([original[k]['beyond'] for k in study.KINDS],[26,30,31])
        self.assertEqual(result['changes']['separate']['beyondFlips'],1)
        self.assertEqual(result['paired']['standard']['farther'],29)
