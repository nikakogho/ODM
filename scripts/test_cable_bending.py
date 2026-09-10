import unittest
import numpy as np
from scripts import cable_bending as b
from experiments import variational_winding as w


class BendingTests(unittest.TestCase):
    def fixture(self):
        m=w.Model(cells=4);q,v=w.initial(m);q[8]=.05;q[11]=-.03;q[14]=.02;q[3:6]=(.1,-.1,.1);return m,q,v

    def test_complete_gradient_including_payout(self):
        m,q,v=self.fixture();p=b.Parameters(.01);force,energy=b.evaluate(m,q,p);gradient=np.zeros(m.size)
        for i in range(m.size):
            delta=np.zeros(m.size);delta[i]=1e-6;gradient[i]=-(b.evaluate(m,q+delta,p)[1]-b.evaluate(m,q-delta,p)[1])/2e-6
        np.testing.assert_allclose(force,gradient,atol=2e-9,rtol=1e-7);self.assertAlmostEqual(force[6],energy/q[6],places=13)

    def test_force_moment_and_rigid_velocity_work(self):
        m,q,v=self.fixture();force,energy=b.evaluate(m,q,b.Parameters(.01));matrix=w.mass(m,q);acc=np.linalg.solve(matrix,force);row=w.evaluate(m,q,acc)
        np.testing.assert_allclose(row['momentum'],0.,atol=1e-12);np.testing.assert_allclose(row['angular_momentum'],0.,atol=1e-12)

    def test_zero_off_and_straight_cable(self):
        m,q,v=self.fixture();force,energy=b.evaluate(m,q,b.Parameters());np.testing.assert_array_equal(force,0.);self.assertEqual(energy,0.)
        q,v=w.initial(m);force,energy=b.evaluate(m,q,b.Parameters(.01));np.testing.assert_allclose(force,0.,atol=1e-14);self.assertAlmostEqual(energy,0.,places=14)

    def test_circular_arc_energy_converges_to_continuum(self):
        rigidity=.01;radius=2.;length=1.;reference=.5*rigidity/radius**2*length;errors=[]
        for cells in (4,8,16,32):
            m=w.Model(cells=cells);q,v=w.initial(m,length=length);q[:3]=-np.asarray(m.outlet)
            for i in range(cells):
                angle=(i+1)*length/cells/radius;q[7+3*i:10+3*i]=(radius*np.sin(angle),radius*(1-np.cos(angle)),0.)
            _,energy=b.evaluate(m,q,b.Parameters(rigidity));expected=rigidity/(length/cells)*(cells-1)*(1-np.cos(length/cells/radius));self.assertAlmostEqual(energy,expected,places=13);errors.append(abs(energy-reference))
        self.assertTrue(all(a>1.8*z for a,z in zip(errors,errors[1:])))

    def test_hairpin_and_invalid_rigidity_rejected(self):
        with self.assertRaises(ValueError):b.Parameters(-1.)
        m=w.Model(cells=2);q,v=w.initial(m);q[10:13]=np.asarray(m.outlet)
        with self.assertRaises(ValueError):b.evaluate(m,q,b.Parameters(.01))


if __name__=='__main__':unittest.main()
