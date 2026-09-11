import unittest
import numpy as np
from scripts import supported_articulated_dual as f


class SupportedTests(unittest.TestCase):
    def test_full_weight_static_current_join_and_under_capacity(self):
        for cells in (1,2,4):
            m,s,reference=f.fixture(cells);energy=f.d.accounted(m,s);q=np.asarray(s.q);v=np.asarray(s.v);n=m.mechanical.cable.size
            acc,_,row=f.d.rhs(m,q,v,np.asarray(s.circuit),(0.,0.),False,False,False)
            locked=f.d.ports.Sticking(m.mechanical.cable,q[:n],v[:n],s.modes)
            reduced,reactions=locked.response(locked.q,locked.v,acc[:n],row['mass'][:n,:n])
            self.assertEqual(set(reactions),{(0,'brake'),(1,'brake')})
            for value in reactions.values():self.assertGreater(abs(value),40.);self.assertLess(abs(value),50.)
            end=f.d.step(m,s,1e-7,brake_capacities=(50.,50.))
            self.assertLess(abs(f.d.accounted(m,end)-energy),1e-8)
            np.testing.assert_allclose(end.v,0.,atol=1e-10)
            with self.assertRaises(f.d.CapacityTransition):f.d.step(m,s,1e-7,brake_capacities=(10.,10.))

    def test_weight_reference_and_gravity_alignment(self):
        m,s,reference=f.fixture();self.assertAlmostEqual(reference['strap_force_per_strap'],120*9.81/2)
        self.assertAlmostEqual(2*reference['receiver_force_per_line'],(160+2*(m.mechanical.cable.mechanical.density*25+.45))*9.81)
        frames=f.d.body.body.frames(m.mechanical.person,np.asarray(s.q)[m.mechanical.cable.size:])
        np.testing.assert_allclose(frames[1][2]-frames[0][2],[0.,-.4,0.],atol=1e-15)


if __name__=='__main__':unittest.main()
