"""Arming screen preserves actual state and does not infer release from time."""
import unittest
import numpy as np
from work import n10_arming_screen as screen


class Tests(unittest.TestCase):
    def parameters(self):
        return screen.base.parameters(next(c for c in screen.base.CASES if c['name']=='medium_throttled'))

    def test_initial_not_ready_and_stowed_pressure_not_active_readiness(self):
        p=self.parameters();y=screen.base.bank.initial(p,[0.]*4)
        self.assertFalse(all(screen.ready(p,y).values()))
        g=p.supply.caliper
        for i in p.active_calipers:
            y[7+8*i]=.001
            y[6+8*i]=(g.ambient_pressure+p.minimum_release_gauge_pressure_Pa+1000)*(g.dead_volume+g.piston_area*.001)/(g.gamma-1)
        self.assertTrue(all(screen.ready(p,y).values()))
        # An overpressure in a stowed caliper still inhibits readiness.
        y[6+8*2]*=20
        self.assertFalse(screen.ready(p,y)['pressure_boundary'])

    def test_short_phases_retain_full_state_and_balance(self):
        p=self.parameters();r=screen.probe(p,.001,.001,1e-7,.001,budget_s=20.)
        self.assertNotIn('error',r)
        self.assertEqual([x['end'] for x in r['phases']],[.001,.002])
        self.assertLess(abs(r['energy_error_J']),1e-5)
        self.assertLess(abs(r['mass_error_kg']),1e-10)
        self.assertFalse(r['ready_through_last_half_second'])
        # First release observation equals the charged boundary pressure.
        final_charge=next(x for x in reversed(r['samples']) if x['phase']=='charge')
        initial_release=next(x for x in r['samples'] if x['phase']=='release')
        np.testing.assert_array_equal(final_charge['gauge_pressure_Pa'],initial_release['gauge_pressure_Pa'])
        self.assertLess(r['final'][0],r['initial'][0])

    def test_invalid_durations_rejected(self):
        for a,b in ((0,1),(1,0),(-1,1),(float('nan'),1),(1,float('inf'))):
            with self.assertRaises(ValueError):screen.probe(self.parameters(),a,b,1e-7,.01)

    def test_restriction_changes_supply_only(self):
        from dataclasses import asdict
        a=asdict(screen.parameters(1e-6));b=asdict(screen.parameters(1e-7))
        self.assertEqual(a['supply']['caliper']['vent_area'],b['supply']['caliper']['vent_area'])
        b['supply']['caliper']['supply_area']=1e-6
        self.assertEqual(a,b)
        for area in (0.,-1.,1e-5,float('nan')):
            with self.assertRaises(ValueError):screen.parameters(area)


if __name__=='__main__':unittest.main()
