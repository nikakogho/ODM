import unittest
import numpy as np
from scripts import cable_angular_audit as a


class AngularAuditTests(unittest.TestCase):
    def test_independent_open_port_matches_total_derivative(self):
        rng=np.random.default_rng(782)
        for flux in ('scalar','directional'):
            for sign in (-1,1):
                m=a.c.Model(a.c.carrier.Model(ea=100.,density=.2,gravity=(.1,-9.81,.2),outlet=(.1,.2,.03),drum_center=(.02,-.04,.01)),flux=flux)
                y=a.c.initial(m,speed=sign*.2);y[:6]=rng.normal(size=6)*.1;y[9:15]=rng.normal(size=6)*.02;y[24:]+=rng.normal(size=len(y)-24)*.001
                drive=rng.normal(size=9)*.01;hook_force=rng.normal(size=3)*.02
                dy,_=a.c.evaluate(m,y,drive=drive,hook_force=hook_force);report=a.rate(m,y,drive=drive,hook_force=hook_force)
                eps=1e-6
                plus=a.c.evaluate(m,y+eps*dy)[1]['angular_momentum'];minus=a.c.evaluate(m,y-eps*dy)[1]['angular_momentum']
                np.testing.assert_allclose((plus-minus)/(2*eps),report['predicted_rate'],atol=1e-7,rtol=1e-7)

    def test_no_fictitious_angular_source_in_uniform_axial_state(self):
        m=a.c.Model(a.c.carrier.Model(ea=100.,density=.2,outlet=(0.,0.,0.),drum_center=(0.,0.,0.)))
        for speed in (-.2,0.,.2):
            np.testing.assert_allclose(a.rate(m,a.c.initial(m,speed=speed))['discrete_angular_source'],0.,atol=1e-12)


if __name__=='__main__':unittest.main()
