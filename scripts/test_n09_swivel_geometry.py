import unittest
import numpy as np
from scipy.spatial.transform import Rotation
from work.n09_swivel_geometry import align,overlap


class SwivelGeometry(unittest.TestCase):
    def test_alignment_preserves_incoming_tangent_and_radius(self):
        E=np.zeros(3);C=np.array([0.,.03,0.]);a=np.array([1.,0.,0.]);n=np.array([0.,0.,1.]);b=np.array([0.,1.,1.])/np.sqrt(2)
        result=align(E,C,n,a,b)
        self.assertAlmostEqual(float(result['axis']@b),0.)
        np.testing.assert_allclose(result['rotation']@a,a,atol=1e-12)
        np.testing.assert_allclose(result['center'],.03*np.cross(result['axis'],a),atol=1e-12)

    def test_frame_covariance(self):
        inputs=[np.zeros(3),np.array([0.,.03,0.]),np.array([0.,0.,1.]),np.array([1.,0.,0.]),np.array([0.,1.,1.])/np.sqrt(2)]
        U=Rotation.from_rotvec([.2,-.5,.4]).as_matrix();t=np.array([1.,2.,3.]);old=align(*inputs)
        new=align(*[U@x+(t if i<2 else 0) for i,x in enumerate(inputs)])
        np.testing.assert_allclose(new['center'],U@old['center']+t,atol=1e-12)
        np.testing.assert_allclose(new['axis'],U@old['axis'],atol=1e-12)

    def test_collinear_rejected(self):
        with self.assertRaises(ValueError):align([0,0,0],[0,.03,0],[0,0,1],[1,0,0],[1,0,0])

    def test_box_overlap_and_touch(self):
        A=dict(center=np.zeros(3),rotation=np.eye(3),half=np.ones(3))
        self.assertTrue(overlap(A,{**A,'center':np.array([1.,0,0])}))
        self.assertFalse(overlap(A,{**A,'center':np.array([2.,0,0])}))
        self.assertFalse(overlap(A,{**A,'center':np.array([3.,0,0])}))


if __name__=='__main__':unittest.main()
