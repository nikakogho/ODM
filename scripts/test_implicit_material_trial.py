import unittest
import numpy as np
from scripts import implicit_material_trial as trial


class ImplicitMaterialTests(unittest.TestCase):
    def test_exact_free_fall_limit(self):
        m=trial.w.Model(cells=2,gravity=(0.,-9.81,0.));q,v=trial.w.initial(m);env=trial.e.Environment(m);duration=.001;row=trial.solve(m,env,q,v,duration);end=np.array(row['final']);expected=q.copy();speed=v.copy()
        for index in (1,8,11):expected[index]-=.5*9.81*duration**2;speed[index]-=9.81*duration
        np.testing.assert_allclose(end[:m.size],expected,atol=1e-10,rtol=0.);np.testing.assert_allclose(end[m.size:2*m.size],speed,atol=1e-10,rtol=0.);self.assertLess(row['max_energy_error'],1e-10)

    def test_stiff_passive_fixture_cross_solver_and_tolerance(self):
        m=trial.w.Model(cells=4,ea=6000.);q,v=trial.w.initial(m,length=.3,stretch=1.001);env=trial.e.Environment(m,dissipation=trial.e.dissipation.Parameters(air_density=0.,strain_viscosity=6.))
        rows=[trial.solve(m,env,q,v,.0001,method,tol) for method,tol in (('Radau',1e-9),('Radau',1e-10),('DOP853',1e-10))]
        for row in rows:self.assertLess(row['max_energy_error'],1e-8);self.assertGreater(row['final'][-1],0.)
        for row in rows[1:]:np.testing.assert_allclose(row['final'],rows[0]['final'],atol=1e-7,rtol=0.)

    def test_bad_solver_or_domain_rejected(self):
        m=trial.w.Model();q,v=trial.w.initial(m);env=trial.e.Environment(m)
        for duration,method,tol in ((1.,'Radau',1e-9),(.001,'bogus',1e-9),(.001,'Radau',.1)):
            with self.assertRaises(ValueError):trial.solve(m,env,q,v,duration,method,tol)


if __name__=='__main__':unittest.main()
