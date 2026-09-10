import unittest
import numpy as np
from scripts import reduced_coulomb as r
from experiments import variational_winding as w,variational_ports as p
from simulation.src.odm_sim import r13_coulomb_modes as modes


class ReducedTests(unittest.TestCase):
    def test_full_and_reduced_port_selection_agree(self):
        rng=np.random.default_rng(67)
        for cells in (2,8,32):
            m=w.Model(cells=cells,person_mass=120.,dry_mass=40.);q,v=w.initial(m);q[3:6]=(.2,-.1,.1);mass=w.mass(m,q)
            g=np.column_stack([p.incidence(m,q,k) for k in ('clutch','brake')])
            for static in (False,True):
                v=np.zeros(m.size) if static else rng.normal(size=m.size);acc=rng.normal(size=m.size);target=rng.normal(size=2)
                for caps in ((0.,0.),(.1,10.),(10.,.1),(100.,100.)):
                    full=modes.choose(np.linalg.inv(mass),v,acc,g,np.ones(2),np.zeros((2,m.size)),caps,caps,target)
                    reduced=r.choose(mass,g,v,acc,target,caps)
                    self.assertEqual(full['modes'],reduced['modes'])


if __name__=='__main__':unittest.main()
