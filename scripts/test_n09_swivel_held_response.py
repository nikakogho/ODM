import unittest
import numpy as np
from experiments import variational_ports as ports
from work import n09_swivel_loaded_initial as initial,n09_swivel_held_response as response,n09_swivel_rope_clearance as clearance
from work import n09_swivel_error_units as units
from scripts import n05_stiff_interval as stiff


class SupportedSwivelResponse(unittest.TestCase):
    def test_only_exact_supported_brake_held_scope_is_enabled(self):
        c,m,e,s,fixed,r=initial.seed(contact_cells=8,free_cells=4);mm=m.mechanical;q=np.array(s.drive.q);v=np.array(s.drive.v)
        self.assertTrue(response.applicable(ports.Sticking(mm,q,v,brake=True,fixed=fixed)))
        self.assertFalse(response.applicable(ports.Sticking(mm,q,v,brake=True,fixed=())))
        self.assertFalse(response.applicable(ports.Sticking(mm,q,v,brake=True,clutch=True,fixed=fixed)))

    def test_response_hook_rejects_nesting_and_restores_after_exception(self):
        original=ports.Sticking.response
        with self.assertRaisesRegex(RuntimeError,'Nested'):
            with response.installed():
                self.assertIsNot(ports.Sticking.response,original)
                with response.installed():pass
        self.assertIs(ports.Sticking.response,original)
        with response.installed() as counts:self.assertEqual(counts['calls'],0)
        self.assertIs(ports.Sticking.response,original)

    def test_bore_clips_crossing_segments_not_just_existing_nodes(self):
        points=np.array([[0.,-1.,0.],[0.,1.,0.]])
        self.assertAlmostEqual(clearance.bore_margin(points,.1,.005,.0025),.0025)
        points[:,0]=.003
        self.assertLess(clearance.bore_margin(points,.1,.005,.0025),0.)
        points[:,1]=1.
        self.assertIsNone(clearance.bore_margin(points,.1,.005,.0025))
        diagonal=np.array([[.1,-1.,0.],[-.1,1.,0.]])
        self.assertAlmostEqual(clearance.bore_margin(diagonal,.1,.05,.0025),.05-.0025-.01025)

    def test_explicit_error_units_do_not_treat_yaw_as_fast_guide_spin(self):
        c,m,e,s,fixed,r=initial.seed(contact_cells=8,free_cells=4);mm=m.mechanical
        active=ports.Sticking(mm,np.array(s.drive.q),np.array(s.drive.v),brake=True,fixed=fixed).active;n=len(active)
        value=units.allocate(mm,active,1e-7)
        np.testing.assert_array_equal(value[:n],np.full(n,1e-9))
        self.assertEqual(value[n+list(active).index(mm.swivel_index)],1e-7)
        self.assertAlmostEqual(value[n+list(active).index(mm.guide_index)],1e-4)
        np.testing.assert_array_equal(value[2*n:],np.full(13,1e-9))
        with self.assertRaises(ValueError):units.allocate(mm,active,1e-3)
        old=stiff.solve_ivp
        with self.assertRaisesRegex(RuntimeError,'Nested'):
            with units.installed(mm,active):
                with units.installed(mm,active):pass
        self.assertIs(stiff.solve_ivp,old)


if __name__=='__main__':unittest.main()
