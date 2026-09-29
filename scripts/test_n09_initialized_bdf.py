import unittest,warnings
import numpy as np
from scipy.integrate import BDF,solve_ivp
from scripts.n09_initialized_bdf import InitializedBDF


class Tests(unittest.TestCase):
    def test_accepted_states_equal_explicitly_initialized_reference(self):
        for rates in ([1.],[1.,1000.]):
            rates=np.array(rates);args=(lambda t,y:-rates*y,0.,np.ones(len(rates)),.1)
            opts=dict(rtol=1e-8,atol=1e-10,max_step=.01,jac=lambda t,y:-np.diag(rates))
            ref=BDF(*args,**opts);ref.D[2:]=0.;candidate=InitializedBDF(*args,**opts)
            with warnings.catch_warnings():
                warnings.simplefilter('error',RuntimeWarning)
                while ref.status=='running':
                    ref.step();candidate.step();self.assertEqual(ref.t,candidate.t);np.testing.assert_array_equal(ref.y,candidate.y)
            self.assertEqual(candidate.status,'finished')

    def test_solve_ivp_dense_output_and_events_remain_available(self):
        def event(t,y):return y[0]-.95
        event.terminal=True;event.direction=-1
        r=solve_ivp(lambda t,y:-y,(0.,1.),[1.],method=InitializedBDF,rtol=1e-9,atol=1e-11,dense_output=True,events=event)
        self.assertEqual(r.status,1);self.assertAlmostEqual(r.t[-1],-np.log(.95),delta=1e-8)
        self.assertAlmostEqual(r.sol(r.t[-1])[0],.95,places=10)


if __name__=='__main__':unittest.main()
