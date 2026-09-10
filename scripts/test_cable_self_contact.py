import unittest
import numpy as np
from scripts import cable_self_contact as c
from experiments import variational_winding as w


class ContactJoinTests(unittest.TestCase):
    def fixture(self):
        x=np.linspace(0.,1.,7);points=np.vstack((np.column_stack((x,0*x,0*x)),np.column_stack((x[::-1],0*x+.004,0*x))));m=w.Model(cells=len(points)-1);q,v=w.initial(m,length=m.cells/6);q[:3]=-np.asarray(m.outlet);q[7:7+3*m.cells]=points[1:].ravel();return m,q,v

    def test_complete_reference_measure_and_position_gradient(self):
        m,q,v=self.fixture();p=c.Parameters(True,order=8);force,energy,pairs=c.evaluate(m,q,p);self.assertGreater(energy,0.);self.assertGreater(pairs,0);self.assertAlmostEqual(force[6],-energy/q[6],places=12)
        for i in (0,1,2,3,4,5,6,14,17,35,38):
            delta=np.zeros(m.size);delta[i]=1e-7;gradient=-(c.evaluate(m,q+delta,p)[1]-c.evaluate(m,q-delta,p)[1])/2e-7
            self.assertAlmostEqual(force[i],gradient,delta=2e-6)

    def test_generalized_contact_has_no_net_force_or_moment(self):
        m,q,v=self.fixture();force,_,_=c.evaluate(m,q,c.Parameters(True));acc=np.linalg.solve(w.mass(m,q),force);row=w.evaluate(m,q,acc)
        np.testing.assert_allclose(row['momentum'],0.,atol=1e-10);np.testing.assert_allclose(row['angular_momentum'],0.,atol=1e-10)

    def test_backend_agreement_and_off_identity(self):
        m,q,v=self.fixture();p=c.Parameters(True);a=c.evaluate(m,q,p);b=c.evaluate(m,q,p,False)
        np.testing.assert_allclose(a[0],b[0],atol=1e-12);self.assertAlmostEqual(a[1],b[1],places=12)
        force,energy,pairs=c.evaluate(m,q,c.Parameters());np.testing.assert_array_equal(force,0.);self.assertEqual((energy,pairs),(0.,0))

    def test_active_fine_exclusion_and_exact_overlap_are_rejected(self):
        m,q,v=self.fixture();q[6]=.1
        with self.assertRaises(ValueError):c.evaluate(m,q,c.Parameters(True))
        m,q,v=self.fixture();q[7+3*6+1:7+3*m.cells:3]=0.
        with self.assertRaises(ValueError):c.evaluate(m,q,c.Parameters(True))


if __name__=='__main__':unittest.main()
