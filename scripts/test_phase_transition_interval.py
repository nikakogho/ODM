import unittest
import numpy as np
from scripts import phase_transition_interval as e,ale_port_event_interval as old,carrier_person_join as person
from scripts.test_carrier_current_join import fixture
from scripts.test_carrier_person_join import model


class TransitionTests(unittest.TestCase):
    def test_old_layout_exact_event_parity(self):
        m=fixture();y=old.phase.current.initial(m,speed=.01,gradient=(1.,0.,0.));caps=(0.,1.);modes=(2,1)
        a,ra=old.advance(m,y,.005,modes=modes,caps=caps,maximum_step=1e-5)
        b,rb=e.advance(m,y,.005,mechanical=m.mechanical,base=old.phase.current.evaluate,heat_indices=np.arange(len(y)-9,len(y)),friction_heat_indices=(len(y)-2,len(y)-1),modes=modes,caps=caps,maximum_step=1e-5)
        np.testing.assert_array_equal(a,b);self.assertEqual(ra['events'],rb['events'])
        self.assertLess(rb['accepted_closure_m'],1e-9)

    def test_actual_person_brake_arrest_refines(self):
        m=model();y=person.initial(m);y[15]=.01
        caps=(0.,5.);modes=person.evaluate(m,y,caps=caps)[1]['modes']
        kw=dict(mechanical=m.drive.mechanical,base=person.evaluate,heat_indices=np.r_[np.arange(m.drive_size-9,m.drive_size),m.size-1],friction_heat_indices=(m.drive_size-2,m.drive_size-1),modes=modes,caps=caps)
        a,ra=e.advance(m,y,.005,maximum_step=1e-5,**kw)
        b,rb=e.advance(m,y,.005,maximum_step=5e-6,method='RK45',**kw)
        self.assertEqual(ra['events'][0]['kind'],'zero_slip');self.assertLess(abs(ra['slip'][1]),1e-9)
        np.testing.assert_allclose(a,b,atol=1e-7,rtol=1e-7);self.assertLess(abs(ra['elapsed']-rb['elapsed']),1e-9)
        self.assertGreater(a[m.drive_size-1],y[m.drive_size-1]);self.assertGreaterEqual(a[-1],y[-1]);self.assertLess(abs(ra['energy_error']),1e-7)

    def test_invalid_heat_and_command_rejected(self):
        m=model();y=person.initial(m)
        kw=dict(mechanical=m.drive.mechanical,base=person.evaluate,heat_indices=(1,1),friction_heat_indices=(m.drive_size-2,m.drive_size-1),modes=(2,2),caps=(0.,0.))
        with self.assertRaises(ValueError):e.advance(m,y,.001,**kw)
        kw['heat_indices']=np.r_[np.arange(m.drive_size-9,m.drive_size),m.size-1]
        with self.assertRaises(ValueError):e.advance(m,y,.001,duty_policy='not a callback',**kw)


if __name__=='__main__':unittest.main()
