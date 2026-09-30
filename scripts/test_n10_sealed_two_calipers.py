import time, unittest
import numpy as np
from scripts import n10_sealed_two_calipers as model


class Tests(unittest.TestCase):
    def test_shared_reservoir_is_owned_once(self):
        p,a,y=model.fixture(())
        before=model.totals(p,a,y)[0];y[13]+=123.
        self.assertAlmostEqual(model.totals(p,a,y)[0]-before,123.,delta=1e-9)

    def test_solver_jacobian_cannot_perturb_jammed_coordinate(self):
        p,a,y=model.fixture((0,))
        t,h=model.integrate(p,a,y,(0,),1e-9,time.perf_counter()+30,end=.001)
        self.assertTrue(np.all(h[:,16]==y[16]));self.assertTrue(np.all(h[:,17]==0.))
        self.assertNotEqual(h[-1,24],h[0,24])
        self.assertGreater(abs(model.rhs(p,a,h[-1],(0,))[1]['jam_reaction_N'][0]),1.)

    def test_moving_jam_rejected_not_reset(self):
        p,a,y=model.fixture((0,));y[17]=1e-12
        with self.assertRaises(ValueError):model.integrate(p,a,y,(0,),1e-9,time.perf_counter()+30,end=.001)


if __name__=='__main__':unittest.main()
