import unittest
import numpy as np
from scripts.curved_cable_equilibrium_oracle import sample
from scripts.curved_cell_reconstruction import reconstruct


class Tests(unittest.TestCase):
    def test_recovers_oracle_faces_including_apparent_slack(self):
        for ea,rho,length,p in ((2.5e6,.015,1.,[600,800,0]),(10000.,.2,3.,[1,-2,1])):
            for n in (8,16,32):
                data=sample(ea,rho,length,n,p,[0,-9.81,0],32)
                for i,g in enumerate(data['gradients']):
                    saved=g.copy();out=reconstruct(g,ea,rho,length/n,[0,-9.81,0])
                    np.testing.assert_array_equal(g,saved)
                    np.testing.assert_allclose(out['face_tractions'],data['face_tractions'][i:i+2],atol=2e-6,rtol=0)
                    self.assertLess(out['average_error'],1e-10)

    def test_zero_gravity_exact_law(self):
        g=np.array([.6,.8,0])*1.001
        out=reconstruct(g,10000.,.2,.5,[0,0,0])
        np.testing.assert_allclose(out['face_tractions'],[[6,8,0],[6,8,0]],atol=1e-10,rtol=0)

    def test_rotation_covariance_and_transverse_derivative(self):
        g=sample(10000.,.2,3.,16,[1,-2,1],[0,-9.81,0],32)['gradients'][3]
        args=(10000.,.2,3/16)
        a=reconstruct(g,*args,[0,-9.81,0])
        q=np.array([[0,0,1],[1,0,0],[0,1,0]])
        b=reconstruct(q@g,*args,q@np.array([0,-9.81,0]))
        np.testing.assert_allclose(b['center_traction'],q@a['center_traction'],atol=1e-9,rtol=0)
        for axis in range(3):
            delta=np.eye(3)[axis]*1e-7
            plus=reconstruct(g+delta,*args,[0,-9.81,0])['center_traction']
            minus=reconstruct(g-delta,*args,[0,-9.81,0])['center_traction']
            np.testing.assert_allclose((plus-minus)/2e-7,a['inverse_compliance'][:,axis],atol=1e-4,rtol=1e-5)

    def test_invalid_and_unqualified_refused(self):
        for g in ([0,0,0],[.5,0,0],[1,0,0],[np.nan,0,0]):
            with self.assertRaises(ValueError):reconstruct(g,10000.,.2,.5,[0,0,0])
        with self.assertRaises(ValueError):reconstruct([1.001,0,0],10000.,.2,.5,[0,-9.81,0],max_evaluations=1)
        with self.assertRaises(ValueError):reconstruct([1.001,0,0],True,.2,.5,[0,-9.81,0])

    def test_compliance_positive_and_symmetric(self):
        g=sample(10000.,.2,3.,8,[1,-2,1],[0,-9.81,0],32)['gradients'][2]
        out=reconstruct(g,10000.,.2,3/8,[0,-9.81,0])
        stiffness=out['inverse_compliance']
        np.testing.assert_allclose(stiffness,stiffness.T,atol=1e-10,rtol=0)
        self.assertGreater(min(np.linalg.eigvalsh(stiffness)),0.)


if __name__=='__main__':unittest.main()
