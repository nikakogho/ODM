from dataclasses import replace
import unittest
import numpy as np
from . import variational_winding as w,variational_compiled as c,variational_ports as ports,variational_electrical as drive
from simulation.src.odm_sim.r30_winding_inputs import reference


class CompiledTests(unittest.TestCase):
    def test_static_projection_matches_reduced_variational_oracle(self):
        m=w.Model(lower_mass=80.,dry_mass=80.);q,v=w.initial(m,stretch=1.002)
        for clutch,brake in ((True,False),(False,True),(True,True)):
            locked=ports.Sticking(m,q,v,clutch=clutch,brake=brake);f=np.zeros(m.size);f[-2]=.1
            expected=locked.evaluate(locked.q,locked.v,f);reactions=locked.reactions(locked.q,locked.v,f)
            for backend in ('reference','compiled'):
                a,r=locked.response(locked.q,locked.v,f,backend)
                np.testing.assert_allclose(a,expected,rtol=1e-9,atol=1e-8)
                for key in r:self.assertAlmostEqual(r[key],reactions[key],delta=1e-9)

    def test_full_electrical_trajectory_agrees_with_reference(self):
        m=drive.Model(w.Model(lower_mass=80.,dry_mass=80.),drive.electrical.from_inputs(reference()))
        compiled=replace(m,numerical_backend='compiled');a=drive.initial(m,mode='clutch',stretch=1.001);b=a
        for _ in range(20):
            a=drive.step(m,a,1e-5,request=-10.);b=drive.step(compiled,b,1e-5,request=-10.)
        np.testing.assert_allclose(a.q,b.q,rtol=0.,atol=1e-11)
        np.testing.assert_allclose(a.v,b.v,rtol=0.,atol=1e-9)
        np.testing.assert_allclose(a.circuit,b.circuit,rtol=0.,atol=1e-10)
    def test_seeded_mass_force_and_energy_equivalence(self):
        rng=np.random.default_rng(619)
        for cells,lower in ((2,0.),(2,80.),(4,80.)):
            m=w.Model(cells=cells,dry_mass=80. if lower else 160.,lower_mass=lower,joint_stiffness=10. if lower else 0.,gravity=(.1,-9.81,.2))
            for _ in range(3):
                q,v=w.initial(m,stretch=1.002);q[3:6]=rng.normal(0,.03,3);v[:]=rng.normal(0,.1,m.size)
                force=rng.normal(0,.2,m.size);a=w.evaluate(m,q,v,force);acc,matrix=c.evaluate_raw(c.parameters(m),q,v,force)
                np.testing.assert_allclose(matrix,a['mass'],rtol=2e-13,atol=2e-12)
                np.testing.assert_allclose(acc,a['acceleration'],rtol=2e-9,atol=2e-8)
                self.assertAlmostEqual(float(w.kinetic(m,q,v)),float(.5*v@a['mass']@v),places=10)


if __name__=='__main__':unittest.main()
