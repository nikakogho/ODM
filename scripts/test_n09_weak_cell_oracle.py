import unittest
import numpy as np
from work.n09_weak_cell_oracle import exact


class WeakOracle(unittest.TestCase):
    def test_initial_state_and_terminal_equilibrium(self):
        args=(.000075,5e7,4000.,1e-4,4e-12,-1e-4)
        np.testing.assert_array_equal(exact(0.,*args),[4e-12,-1e-4])
        np.testing.assert_allclose(exact(.01,*args),[2e-12,0.],atol=1e-16,rtol=0)

    def test_both_sides_of_return_are_continuous(self):
        args=(.000075,5e7,4000.,1e-4,4e-12,-1e-4);m,k,c,f,x,v=args
        t=(-v+np.sqrt(v*v-2*f/m*x))/(f/m)
        left=exact(t,*args);right=exact(t+1e-14,*args)
        self.assertLess(abs(left[0]),1e-20)
        self.assertLess(abs(right[1]-left[1]),1e-9)


if __name__=='__main__':unittest.main()
