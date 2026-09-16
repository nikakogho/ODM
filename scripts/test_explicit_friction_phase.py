import unittest
import numpy as np
from scripts import explicit_friction_phase as phase,carrier_person_join as person
from scripts.test_carrier_current_join import fixture
from scripts.test_carrier_person_join import model


class ExplicitPhaseTests(unittest.TestCase):
    def test_old_layout_full_derivative_and_phase_parity(self):
        rng=np.random.default_rng(91306);m=fixture();current=phase.reference.current
        for i in range(12):
            y=current.initial(m,speed=0. if i%3==0 else .1);y[3:6]=rng.normal(size=3)*.05
            if i%3:y[16:18]=rng.normal(size=2)
            caps=(100.,100.) if i%3==0 else (.02,.03)
            _,r=current.evaluate(m,y,.1,caps);kw=dict(modes=r['modes'])
            a,ra=phase.reference.evaluate(m,y,.1,caps,**kw)
            b,rb=phase.evaluate(m,y,.1,caps,mechanical=m.mechanical,base=current.evaluate,friction_heat_indices=(len(y)-2,len(y)-1),**kw)
            np.testing.assert_array_equal(a,b);np.testing.assert_array_equal(ra['port_forces'],rb['port_forces'])

    def test_appended_person_friction_does_not_overwrite_body_or_heat(self):
        m=model();y=person.initial(m);y[15]=.1;y[16:18]=(.03,.04);y[m.drive_size+m.person.size+1]=.1
        saved=y.copy();a,ra=person.evaluate(m,y,.1,(.02,.03))
        b,rb=phase.evaluate(m,y,.1,(.02,.03),mechanical=m.drive.mechanical,base=person.evaluate,
            friction_heat_indices=(m.drive_size-2,m.drive_size-1),modes=ra['modes'])
        np.testing.assert_allclose(a,b,atol=1e-9,rtol=1e-10);np.testing.assert_array_equal(y,saved)
        self.assertEqual(b[-1],a[-1]);self.assertGreater(b[-1],0.)
        self.assertLess(abs(rb['internal_port_balance']),1e-8)

    def test_capacity_crossing_probe_and_misowned_heat_rejected(self):
        m=model();y=person.initial(m);y[15:18]=0.
        kw=dict(mechanical=m.drive.mechanical,base=person.evaluate,friction_heat_indices=(m.drive_size-2,m.drive_size-1),modes=(2,0))
        with self.assertRaises(phase.Transition):phase.evaluate(m,y,**kw)
        _,r=phase.evaluate(m,y,probe=True,**kw);self.assertGreater(abs(r['port_forces'][1]),0.)
        for ids in ((1,1),(m.size-2,m.size-1),(m.drive_size-1,m.drive_size-2)):
            kw['friction_heat_indices']=ids
            with self.assertRaises(ValueError):phase.evaluate(m,y,**kw)


if __name__=='__main__':unittest.main()
