from dataclasses import replace
import unittest
import numpy as np
from scipy.integrate import solve_ivp
from scripts import n10_caliper_body_heat as heat


class Tests(unittest.TestCase):
    def test_closed_form_finite_gas_body_relaxation(self):
        p = heat.Parameters((20.,), (0.,))
        cg, ta, tg, tb, conductance = 2., 300., 420., 310., 3.
        def rhs(t, y):
            rate, q, _ = heat.exchange(p, y[1:2], [y[0]/cg], [conductance], [0.], ta)
            return np.r_[q, rate]
        initial = np.array([cg*tg, p.capacity_J_K[0]*(tb-ta), 0.])
        end = solve_ivp(rhs, (0., 2.), initial, rtol=1e-11, atol=1e-11).y[:, -1]
        average = (cg*tg+20*tb)/22
        gap = (tg-tb)*np.exp(-conductance*(1/cg+1/20)*2)
        self.assertAlmostEqual(end[0]/cg, average+20/22*gap, delta=2e-8)
        self.assertAlmostEqual(ta+end[1]/20, average-cg/22*gap, delta=2e-8)
        self.assertAlmostEqual(sum(end), sum(initial), delta=1e-10)

    def test_passive_signed_paths_independent_bodies(self):
        p = heat.Parameters((10., 20.), (2., 3.))
        rate, q, meta = heat.exchange(p, [100., -200.], [330., 280.], [1., 2.], [4., 5.], 300.)
        self.assertAlmostEqual(sum(rate)+sum(q), 9., delta=1e-12)
        self.assertTrue(np.all(q*(meta['caliper_body_temperature_K']-[330.,280.]) >= 0))
        self.assertLess(meta['caliper_body_to_ambient_W'][1], 0.)
        changed, _, _ = heat.exchange(p, [100., 0.], [330., 280.], [1., 2.], [4., 5.], 300.)
        self.assertEqual(changed[0], rate[0])

    def test_actual_bank_rates_keep_energy_mass_and_unrelated_channels(self):
        bp = heat.bank.Parameters()
        p = heat.Parameters((100., 200., 300., 400.), (0., .1, .2, .3))
        controls = (heat.bank.supply.gas.Control(release=True),)*4
        y = heat.bank.initial(bp, [0.]*4)
        for i in range(4):
            j = 5+8*i
            y[j+1] *= 1.1+.03*i
            y[j+3] = (.01, -.02, .03, -.01)[i]
        state = np.r_[y, [10., -20., 30., -40.], 7.]
        original, _ = heat.bank.evaluate(bp, y, controls, 50., [0.]*4)
        rate, meta = heat.evaluate(p, bp, state, controls, 50., [0.]*4)
        changed = {6+8*i for i in range(4)} | {12+8*i for i in range(4)}
        for i in range(bp.size):
            if i not in changed: self.assertEqual(rate[i], original[i])
        # The entire change is conservative, independently of the old bank balance.
        correction = sum(rate[i]-original[i] for i in changed)+sum(rate[bp.size:])
        self.assertAlmostEqual(correction, 0., delta=1e-12)
        for eps in (1e-7, 3e-8):
            derivative = (heat.accounted(p,bp,state+eps*rate,[0.]*4)-heat.accounted(p,bp,state-eps*rate,[0.]*4))/(2*eps)
            # This supported bank is fed by an external electrical source.
            # Its pilot work remains in the existing valve heat ledger.
            self.assertAlmostEqual(derivative, meta['pilot_power_W'], delta=1e-4)
        np.testing.assert_allclose(rate[[12+8*i for i in range(4)]], 0., atol=1e-14)
        self.assertGreater(sum(meta['piston_dissipation_to_body_W']), 0.)

    def test_zero_exchange_keeps_mechanics_and_moves_damper_heat_once(self):
        bp = heat.bank.Parameters(supply=replace(heat.bank.supply.Parameters(),
            caliper=replace(heat.bank.supply.Parameters().caliper, chamber_conductance=0.)))
        p = heat.Parameters((100.,)*4, (0.,)*4)
        y = heat.bank.initial(bp, [0.]*4); y[8] = .1
        c = (heat.bank.supply.gas.Control(),)*4
        old, _ = heat.bank.evaluate(bp,y,c,50.,[0.]*4)
        new, meta = heat.evaluate(p,bp,np.r_[y,np.zeros(5)],c,50.,[0.]*4)
        self.assertEqual(new[8], old[8])
        self.assertAlmostEqual(new[bp.size], old[12], delta=1e-12)
        self.assertAlmostEqual(new[12], 0., delta=1e-12)

    def test_invalid_owners_temperatures_and_negative_dissipation(self):
        for capacities, conductance in (((0.,),(0.,)), ((1.,),(float('nan'),)), ((1.,2.),(0.,)), ((True,),(0.,))):
            with self.assertRaises(ValueError): heat.Parameters(capacities,conductance)
        p = heat.Parameters((1.,),(0.,))
        for energy, dissipation in (([-301.],[0.]),([0.],[-1.])):
            with self.assertRaises(ValueError): heat.exchange(p,energy,[300.],[1.],dissipation,300.)
        with self.assertRaises(ValueError): heat.evaluate(p,heat.bank.Parameters(),np.zeros(1),(),50.,[0.]*4)


if __name__ == '__main__': unittest.main()
