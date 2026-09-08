from itertools import product, islice
import unittest
import numpy as np
from simulation.src.odm_sim import r13_coulomb_modes as m


class LazyModeTests(unittest.TestCase):
    def test_exact_old_stable_order(self):
        rng=np.random.default_rng(131940); options=((0,1,-1),(1,),(-1,),(2,))
        for _ in range(100):
            selected=[options[int(rng.integers(4))] for _ in range(int(rng.integers(1,9)))]
            reference=sorted(product(*selected),key=lambda row:sum(x in (-1,1) for x in row))
            self.assertEqual(list(m.ordered_modes(selected)),reference)

    def test_sixteen_static_contacts_do_not_allocate_all_candidates(self):
        iterator=m.ordered_modes([(0,1,-1)]*16)
        first=list(islice(iterator,4))
        self.assertEqual(first[0],(0,)*16)
        self.assertEqual(first[1],(0,)*15+(1,))
        n=16
        row=m.choose(np.eye(n),np.zeros(n),np.zeros(n),np.eye(n),np.ones(n),np.zeros((n,n)),np.ones(n),np.ones(n)*.5)
        self.assertEqual(row['modes'],(0,)*n); self.assertEqual(row['modes_tested'],1)

    def test_search_budget_is_still_a_numerical_guard(self):
        with self.assertRaisesRegex(m.EnergyError,'budget exhausted'):
            m.choose(np.eye(2),np.zeros(2),np.array((10.,10.)),np.eye(2),np.ones(2),np.zeros((2,2)),np.ones(2),np.ones(2)*.5,max_modes=1)
