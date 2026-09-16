import unittest
import numpy as np
from scripts import carrier_person_backend as backend,rotating_locked_core as core
from scripts.test_carrier_person_join import model


class BodyBackendTests(unittest.TestCase):
    def test_full_join_random_state_parity(self):
        m=model();fast=backend.evaluator();rng=np.random.default_rng(13020)
        for i in range(12):
            y=backend.join.initial(m);n=m.drive_size;p=m.person.size
            y[3:6]=rng.normal(size=3)*.05;y[9:18]=rng.normal(size=9)*.01
            y[n+3:n+p]=rng.normal(size=p-3)*.03;y[n+p:n+2*p]=rng.normal(size=p)*.01
            a,ra=backend.join.evaluate(m,y,.05,(.02,.03));b,rb=fast(m,y,.05,(.02,.03))
            np.testing.assert_allclose(a,b,atol=1e-9,rtol=1e-9)
            for key in ('accounted','momentum','angular_momentum','internal_port_balance'):
                np.testing.assert_allclose(ra[key],rb[key],atol=1e-8,rtol=1e-10)

    def test_locked_trajectory_parity(self):
        m=model();y=backend.join.initial(m);y[15:18]=0.
        kwargs=dict(mechanical=m.drive.mechanical,heat_indices=np.r_[np.arange(m.drive_size-9,m.drive_size),m.size-1],clutch=True,duty=.03,maximum_step=.00005)
        a,ra=core.advance(m,y,.0002,evaluate=backend.join.evaluate,**kwargs)
        b,rb=core.advance(m,y,.0002,evaluate=backend.evaluator(),**kwargs)
        np.testing.assert_allclose(a,b,atol=1e-8,rtol=1e-9)
        self.assertLess(abs(rb['energy_error']),1e-7)


if __name__=='__main__':unittest.main()
