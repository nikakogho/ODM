import unittest
import numpy as np
from scripts import rotating_locked_core as core,carrier_locked_interval as old
from scripts.test_carrier_current_join import fixture
from scripts.test_carrier_person_join import model
from scripts import carrier_person_join as person


class SharedCoreTests(unittest.TestCase):
    def test_original_layout_recovers_existing_interval(self):
        m=fixture();y=old.current.initial(m,speed=0.);heat=np.arange(len(y)-9,len(y))
        for method in ('RK45','Radau'):
            a,ra=old.advance(m,y,.0001,brake=True,duty=.05,method=method,maximum_step=.00005)
            b,rb=core.advance(m,y,.0001,mechanical=m.mechanical,evaluate=old.current.evaluate,heat_indices=heat,brake=True,duty=.05,method=method,maximum_step=.00005)
            np.testing.assert_array_equal(a,b)
            for key in ('energy_error','numerical_defect','calls','accepted_steps'):self.assertEqual(ra[key],rb[key])

    def test_constant_policy_and_separate_body_heat_layout(self):
        m=model();y=person.initial(m);y[15:18]=0.;heat=np.r_[np.arange(m.drive_size-9,m.drive_size),m.size-1]
        kwargs=dict(mechanical=m.drive.mechanical,evaluate=person.evaluate,heat_indices=heat,clutch=True,maximum_step=.00005)
        a,ra=core.advance(m,y,.0001,duty=.03,**kwargs)
        b,rb=core.advance(m,y,.0001,duty_policy=lambda t,s:.03,**kwargs)
        np.testing.assert_array_equal(a,b);self.assertLess(abs(ra['energy_error']),1e-7)
        self.assertGreater(a[-1],0.);self.assertTrue(np.all(a[heat]>=0.))
        radius=person.current.cable.carrier.geometry(m.drive.mechanical.carrier,a[6])[0]
        self.assertLess(abs(a[17]-a[15]/radius),1e-12)

    def test_invalid_heat_map_and_policy(self):
        m=fixture();y=old.current.initial(m,speed=0.)
        for heat in ([0],[len(y)],[len(y)-1]*2,[]):
            with self.assertRaises(ValueError):core.advance(m,y,.0001,mechanical=m.mechanical,evaluate=old.current.evaluate,heat_indices=heat)
        with self.assertRaises(ValueError):core.advance(m,y,.0001,mechanical=m.mechanical,evaluate=old.current.evaluate,heat_indices=list(range(len(y)-9,len(y))),duty_policy=1.)

    def test_geometry_monitor_excludes_jacobian_probes(self):
        m=fixture();y=old.current.initial(m,speed=0.);maximum=0.
        def observe(model,state,*args,**kwargs):
            nonlocal maximum
            maximum=max(maximum,float(np.max(abs(core.geometry.error(m.mechanical,state)))))
            return old.current.evaluate(model,state,*args,**kwargs)
        _,report=core.advance(m,y,.0001,mechanical=m.mechanical,evaluate=observe,heat_indices=np.arange(len(y)-9,len(y)),brake=True,duty=.05,method='Radau',maximum_step=.00005)
        self.assertGreater(maximum,1e-7)
        self.assertLess(report['maximum_accepted_cable_closure_m'],1e-10)


if __name__=='__main__':unittest.main()
