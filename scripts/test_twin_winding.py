import unittest
from dataclasses import replace
import numpy as np
from experiments import variational_winding as w
from scripts import twin_winding as t


class TwinTests(unittest.TestCase):
    def model(self):return t.Model(w.Model(cells=1,dry_mass=40.,person_mass=120.,ea=100.))

    def test_common_body_mass_is_not_doubled(self):
        m=self.model();q,v=t.initial(m);shift=np.array((.2,-.3,.1));v[:3]=shift;v[6:9]=shift
        for i in (0,1):v[m.indices(i)[7:10]]=shift
        matrix=t.mass(m,q);expected=160.+2*(m.mechanical.hook_mass+m.mechanical.density*m.mechanical.total_length)
        self.assertAlmostEqual(float(v@matrix@v),expected*float(shift@shift),places=10)

    def test_assembled_equations_match_independent_global_derivatives(self):
        m=self.model();m=replace(m,mechanical=replace(m.mechanical,gravity=(.1,-9.81,.2)));q,v=t.initial(m,stretch=1.01);q[3:6]=(.1,-.1,.02);q[9:12]=(-.05,.1,.01)
        rng=np.random.default_rng(76);v[:]=rng.normal(0,.1,m.size);force=rng.normal(0,.2,m.size)
        row=t.evaluate(m,q,v,force);expected=t.oracle(m,q,v,force)
        np.testing.assert_allclose(row['acceleration'],expected,rtol=1e-9,atol=1e-8);np.linalg.cholesky(row['mass'])

    def test_one_motor_reacts_on_shared_housing_and_other_rotor(self):
        m=self.model();q,v=t.initial(m);force=np.zeros(m.size);force[m.indices(0)[-2]]=1.
        acc=t.evaluate(m,q,v,force)['acceleration']
        self.assertGreater(abs(acc[5]),1e-6);self.assertGreater(abs(acc[m.indices(1)[-2]]),1e-6)
        # Internal relative-coordinate torque supplies no external momentum.
        row=t.evaluate(m,q,acc)
        np.testing.assert_allclose(row['momentum'],0.,atol=1e-9);np.testing.assert_allclose(row['angular_momentum'],0.,atol=1e-9)

    def test_twin_dynamics_refine_and_account_actuator_work(self):
        m=self.model();q0,v0=t.initial(m,stretch=1.01);energy=t.evaluate(m,q0,v0)['energy'];force=np.zeros(m.size);force[m.indices(0)[-2]]=.01
        results=[]
        for count,dt in ((10,1e-5),(20,5e-6)):
            q=q0.copy();v=v0.copy();work=0.
            for _ in range(count):q,v,increment=t.step(m,q,v,dt,force);work+=increment
            row=t.evaluate(m,q,v);self.assertLess(abs(row['energy']-energy-work),1e-8)
            np.testing.assert_allclose(row['momentum'],0.,atol=1e-9);np.testing.assert_allclose(row['angular_momentum'],0.,atol=1e-9);results.append((q,v))
        for i in (0,1):np.testing.assert_allclose(results[0][i],results[1][i],atol=1e-8,rtol=0.)


if __name__=='__main__':unittest.main()
