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

    def test_cancellation_tolerance_preserves_static_modes(self):
        m=w.Model(person_mass=120.);q,v=w.initial(m);v[:3]=1e4;v[6]=.123456789;v[-1]=np.nextafter(v[6]/p.radius(m,q[6]),float('inf'))
        mass=w.mass(m,q);g=np.column_stack([p.incidence(m,q,k) for k in ('clutch','brake')]);acc=np.zeros(m.size);target=np.zeros(2);caps=(10.,0.)
        full=modes.choose(np.linalg.inv(mass),v,acc,g,np.ones(2),np.zeros((2,m.size)),caps,caps,target)
        reduced=r.choose(mass,g,v,acc,target,caps)
        self.assertEqual(full['modes'],(0,2));self.assertEqual(reduced['modes'],full['modes'])

    def test_four_port_shared_body_reduction(self):
        from scripts import twin_winding as twin
        model=twin.Model(w.Model(cells=1,person_mass=120.,dry_mass=40.));q,v=twin.initial(model);mass=twin.mass(model,q);g=np.zeros((model.size,4))
        for i in (0,1):
            index=model.indices(i)
            for j,kind in enumerate(('clutch','brake')):g[index,2*i+j]=p.incidence(model.component(i),q[index],kind)
        acc=np.random.default_rng(2).normal(size=model.size);target=np.zeros(4);caps=(10.,0.,.1,1.)
        full=modes.choose(np.linalg.inv(mass),v,acc,g,np.ones(4),np.zeros((4,model.size)),caps,caps,target);reduced=r.choose(mass,g,v,acc,target,caps)
        self.assertEqual(full['modes'],reduced['modes'])


if __name__=='__main__':unittest.main()
