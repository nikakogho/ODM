import unittest
from dataclasses import replace
import numpy as np
from scripts import n09_transport as transport
from experiments import variational_compiled as compiled


class Tests(unittest.TestCase):
    def test_guide_spin_and_nonuniform_partition_remain_in_scalar_energy(self):
        from scripts.test_n09_rolling_guide import config
        from scripts import n09_mesh_contract as mesh
        from dataclasses import asdict
        c=config();p=mesh.outlet_refined(2,2,.15,.3,19.9);c['cable'].update(cells=4,partition=asdict(p))
        m,e,s,_=transport.a.build(c);mm=m.mechanical;q=np.array(s.drive.q);v=np.random.default_rng(77).normal(0,.03,mm.size);v[mm.guide_index]=200.
        expected=.5*v@transport.a.w.mass(mm,q)@v+transport.a.w.potential(mm,q)
        self.assertAlmostEqual(compiled.mechanical_energy(compiled.parameters(mm),q,v),expected,delta=1e-8)
        drive=replace(s.drive,q=tuple(q),v=tuple(v))
        self.assertAlmostEqual(transport.a.d.accounted(m,drive),transport.a.d.accounted(replace(m,numerical_backend='reference'),drive),delta=1e-8)

    def test_scalar_energy_matches_independent_dense_mass_in_seeded_states(self):
        for n in (2,16,32):
            _,m,e,s,_,_=transport.fixture('curved_payout',n,viscosity=20.);mm=m.mechanical
            rng=np.random.default_rng(n)
            for sign in (-1,1):
                q=np.asarray(s.drive.q).copy();v=rng.normal(0,.03,mm.size);v[6]=sign*.5;q[3:6]+=(.01,-.01,.02)
                expected=.5*v@transport.a.w.mass(mm,q)@v+transport.a.w.potential(mm,q)
                actual=compiled.mechanical_energy(compiled.parameters(mm),q,v)
                self.assertAlmostEqual(actual,expected,delta=1e-8)
                drive=replace(s.drive,q=tuple(q),v=tuple(v))
                self.assertAlmostEqual(transport.a.d.accounted(m,drive),transport.a.d.accounted(replace(m,numerical_backend='reference'),drive),delta=1e-8)


if __name__=='__main__':unittest.main()
