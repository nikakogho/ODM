"""Finite-wall identities, closed-form heat exchange and actual runtime join."""
from dataclasses import replace
import json,unittest
import numpy as np
from scipy.integrate import solve_ivp
from scripts import n10_gas_wall as wall,n10_caliper_bank as bank,variational_restart as restart,n10_service_actuation as act
from scripts import test_n10_bank_relief as fixture
from experiments import variational_electrical as d,variational_environment as e,variational_hybrid as h


class Tests(unittest.TestCase):
    def test_passive_signed_exchange_and_invalid_inputs(self):
        p=wall.Parameters(gas_conductance_W_K=(2.,3.),ambient_conductance_W_K=(1.,1.))
        for temps in ((400.,250.),(250.,400.)):
            rates,q,meta=wall.evaluate(p,[10.,-10.,0.],temps,298.15)
            self.assertAlmostEqual(sum(rates)+sum(q),0.,delta=1e-12)
            self.assertTrue(np.all(q*(meta['wall_temperature_K']-temps)>=0))
        for kwargs in (dict(capacity_J_K=(0.,1.)),dict(gas_conductance_W_K=(1.,-1.)),dict(ambient_conductance_W_K=(float('nan'),0.))):
            with self.assertRaises(ValueError):wall.Parameters(**kwargs)
        with self.assertRaises(ValueError):wall.evaluate(p,[-1e9,0.,0.],[300.,300.],298.15)

    def test_independent_closed_form_two_capacity_exchange(self):
        # A sealed constant-volume gas has capacity m*cv. Finite wall is not
        # an infinite ambient-temperature clamp, even with no ambient loss.
        cg=2.;cw=20.;conductance=3.;ta=300.;tg0=420.;tw0=310.
        p=wall.Parameters(capacity_J_K=(cw,30.),gas_conductance_W_K=(conductance,0.))
        def rhs(t,y):
            rate,q,_=wall.evaluate(p,y[1:],[y[0]/cg,ta],ta)
            return np.r_[q[0],rate]
        initial=np.array([cg*tg0,cw*(tw0-ta),0.,0.]);end=solve_ivp(rhs,(0,2),initial,rtol=1e-11,atol=1e-11).y[:,-1]
        average=(cg*tg0+cw*tw0)/(cg+cw);gap=(tg0-tw0)*np.exp(-conductance*(1/cg+1/cw)*2)
        self.assertAlmostEqual(end[0]/cg,average+cw/(cg+cw)*gap,delta=2e-8)
        self.assertAlmostEqual(ta+end[1]/cw,average-cg/(cg+cw)*gap,delta=2e-8)
        self.assertAlmostEqual(sum(end),sum(initial),delta=1e-10)

    def fixture(self):
        m,s,fixed=fixture.Tests().fixture(True)
        p=replace(m.caliper_bank,walls=wall.Parameters(gas_conductance_W_K=(.3,.5),ambient_conductance_W_K=(.2,.1)))
        return replace(m,caliper_bank=p),replace(s,bank_state=(*s.bank_state,10.,-5.,0.)),fixed

    def test_disabled_wall_exactly_preserves_old_bank(self):
        p=bank.Parameters();y=bank.initial(p,[0.]*4);c=(bank.supply.gas.Control(),)*4
        old,_=bank.evaluate(p,y,c,50.,[0.]*4)
        pp=replace(p,walls=wall.Parameters());actual,_=bank.evaluate(pp,np.r_[y,0.,0.,0.],c,50.,[0.]*4)
        np.testing.assert_array_equal(actual[:-3],old);np.testing.assert_array_equal(actual[-3:],[0.,0.,0.])
        self.assertEqual(bank.accounted(p,y,[0.]*4),bank.accounted(pp,np.r_[y,0.,0.,0.],[0.]*4))
        with self.assertRaises(ValueError):replace(pp,supply=replace(pp.supply,manifold_conductance=.1))

    def test_actual_rhs_mass_energy_and_signed_ledger(self):
        m,s,fixed=self.fixture();p=m.caliper_bank;y,rhs,finish=d.interval(m,s,brake_capacity=None,fixed=fixed);rate=rhs(y)
        expected,_=bank.evaluate(p,s.bank_state,s.bank_controls,50.,d.bank_gravity(m,s.q))
        np.testing.assert_array_equal(rate[-p.size:],expected)
        eps=1e-7;plus=finish(y+eps*rate,0.,check=False);minus=finish(y-eps*rate,0.,check=False)
        self.assertAlmostEqual((d.accounted(m,plus)-d.accounted(m,minus))/(2*eps),0.,delta=2e-4)
        self.assertAlmostEqual((bank.mass_accounted(p,plus.bank_state)-bank.mass_accounted(p,minus.bank_state))/(2*eps),0.,delta=1e-9)
        positive=rhs.ledger_indices[list(rhs.ledger_positive_indices)];start=len(y)-p.size
        self.assertIn(start+p.valve_end+2,positive);self.assertNotIn(len(y)-1,positive)
        self.assertNotIn(start+p.wall_start,rhs.ledger_indices)
        self.assertEqual(rhs.derivative_scales[start+p.valve_end+1],.001)
        self.assertEqual(finish(y,0.),s)

    def test_strict_full_restart_and_next_rhs(self):
        m,s,fixed=self.fixture();env=e.Environment(m.mechanical,())
        schedule=[dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=None,isolated=True,**act.commands(m,s))]
        packet=restart.pack(m,env,h.State(s),schedule,dt=1e-6,energy_reference=d.accounted(m,s))
        mm,ee,ss,*_=restart.unpack(json.dumps(packet));self.assertEqual((mm,ee,ss),(m,env,h.State(s)))
        y,rhs,_=d.interval(m,s,brake_capacity=None,fixed=fixed);z,rr,_=d.interval(mm,ss.drive,brake_capacity=None,fixed=fixed)
        np.testing.assert_array_equal(rhs(y),rr(z))
        raw=packet['payload']['model']['caliper_bank'];raw.pop('walls')
        with self.assertRaisesRegex(ValueError,'Exact caliper-bank'):restart.restore(bank.Parameters(),raw)


if __name__=='__main__':unittest.main()
