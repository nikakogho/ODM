import unittest
import numpy as np
from scripts import twin_static_ports as p,two_drive_circuit as d,twin_winding as t
from scripts import test_two_drive_circuit as circuit_tests


class TwinStaticTests(unittest.TestCase):
    def test_independent_static_modes_preserve_exact_ports_and_energy(self):
        m=circuit_tests.TwoDriveTests().model()
        for modes in (('clutch','clutch'),('both','clutch'),('brake','both')):
            s=d.initial(m,modes=modes,stretch=1.001);energy=d.accounted(m,s)
            for _ in range(10):s=d.step(m,s,1e-5,(-10.,20.))
            locked=p.Sticking(m.mechanical,s.q,s.v,s.modes)
            np.testing.assert_allclose(locked.incidence(np.array(s.q)).T@np.array(s.v),0.,atol=1e-12)
            self.assertLess(abs(d.accounted(m,s)-energy),1e-7)
            row=t.evaluate(m.mechanical,np.array(s.q),np.array(s.v))
            for key in ('momentum','angular_momentum'):np.testing.assert_allclose(row[key],0.,atol=1e-9)

    def test_clutch_retrieval_and_braked_other_line(self):
        m=circuit_tests.TwoDriveTests().model();s=d.initial(m,modes=('clutch','both'))
        for _ in range(20):s=d.step(m,s,1e-5,(-100.,0.))
        first=m.mechanical.indices(0);second=m.mechanical.indices(1)
        self.assertLess(s.q[first[6]],1.);self.assertEqual(s.q[second[6]],1.);self.assertEqual(s.v[second[6]],0.)

    def test_unqualified_static_capacity_is_rejected(self):
        m=circuit_tests.TwoDriveTests().model();s=d.initial(m,modes=('both','both'),stretch=1.01)
        with self.assertRaises(ValueError):d.step(m,s,1e-5,brake_capacities=(.00001,.00001))


if __name__=='__main__':unittest.main()
