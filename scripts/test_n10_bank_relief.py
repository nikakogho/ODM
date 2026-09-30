"""Relief joins shared gas/bus/mechanics without a second supply owner."""
from dataclasses import asdict,replace
import json,unittest
import numpy as np
from scripts import n10_caliper_bank as bank,n10_service_actuation as actuation,variational_restart as restart,n05_stiff_interval as stiff
from scripts import test_n10_bank_runtime as fixture
from experiments import variational_electrical as d,variational_hybrid as h,variational_environment as e


class Tests(unittest.TestCase):
    def fixture(self,charged=False):
        m,s,fixed=fixture.Tests().fixture();p=replace(m.caliper_bank,relief=bank.relief_port.Parameters());m=replace(m,caliper_bank=p)
        y=np.r_[s.bank_state,0.,0.,0.]
        if charged:
            g=p.supply.caliper;y[3]=(g.ambient_pressure+665000.)*g.reservoir_volume/(g.gamma-1);y[-3]=.3
        return m,replace(s,bank_state=tuple(y)),fixed

    def test_closed_optional_relief_preserves_original_rates(self):
        m,s,fixed=self.fixture();p=m.caliper_bank
        new,_=bank.evaluate(p,s.bank_state,s.bank_controls,50.,[0.]*4)
        old,_=bank.evaluate(replace(p,relief=None),s.bank_state[:-3],s.bank_controls,50.,[0.]*4)
        np.testing.assert_array_equal(new[:-3],old);np.testing.assert_array_equal(new[-3:],[0.,0.,0.])
        self.assertEqual(bank.accounted(p,s.bank_state,[0.]*4),bank.accounted(replace(p,relief=None),s.bank_state[:-3],[0.]*4))

    def test_actual_rhs_energy_mass_and_positive_ledger_mapping(self):
        m,s,fixed=self.fixture(True);y,rhs,finish=d.interval(m,s,brake_capacity=None,fixed=fixed);rate=rhs(y)
        expected,_=bank.evaluate(m.caliper_bank,s.bank_state,s.bank_controls,50.,d.bank_gravity(m,s.q))
        np.testing.assert_array_equal(rate[-m.caliper_bank.size:],expected)
        eps=1e-7;plus=finish(y+eps*rate,0.,check=False);minus=finish(y-eps*rate,0.,check=False)
        self.assertAlmostEqual((d.accounted(m,plus)-d.accounted(m,minus))/(2*eps),0.,delta=2e-4)
        self.assertAlmostEqual((bank.mass_accounted(m.caliper_bank,plus.bank_state)-bank.mass_accounted(m.caliper_bank,minus.bank_state))/(2*eps),0.,delta=1e-9)
        self.assertEqual(rhs.ledger_indices[-1],len(y)-1)
        self.assertEqual(rhs.derivative_scales[-2],.001)
        positive=rhs.ledger_indices[list(rhs.ledger_positive_indices)]
        start=len(y)-m.caliper_bank.size
        for i in range(4):self.assertIn(start+m.caliper_bank.air_size+3*i+2,positive)
        self.assertIn(len(y)-1,positive);self.assertNotIn(start+m.caliper_bank.air_size-1,positive)
        self.assertEqual(finish(y,0.),s)

    def test_fault_restart_and_owned_schedule(self):
        m,s,fixed=self.fixture(True);s=replace(s,bank_relief_fault='closed')
        env=e.Environment(m.mechanical,());row=dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=None,isolated=True,**actuation.commands(m,s))
        packed=restart.pack(m,env,h.State(s),[row],dt=1e-6,energy_reference=d.accounted(m,s))
        mm,ee,ss,*_=restart.unpack(json.dumps(packed));self.assertEqual((mm,ee,ss),(m,env,h.State(s)))
        y,rhs,finish=d.interval(m,s,brake_capacity=None,fixed=fixed)
        self.assertEqual(finish(y,0.).bank_relief_fault,'closed');self.assertLess(rhs(y)[-3],0.)
        del row['bank_relief_fault']
        with self.assertRaises(ValueError):restart.commands([row],m)
        with self.assertRaises(ValueError):d.validate(m,replace(s,bank_relief_fault='broken'))
        old=replace(m,caliper_bank=replace(m.caliper_bank,relief=None))
        with self.assertRaises(ValueError):d.validate(old,replace(s,bank_state=s.bank_state[:-3]))

    def test_relief_exports_never_change_active_disc_capacity(self):
        m,s,_=self.fixture(True);p=m.caliper_bank;before=bank.capacity(p,s.bank_state)
        y=list(s.bank_state);y[-2:]=[.01,100.]
        self.assertEqual(bank.capacity(p,y),before)
        self.assertAlmostEqual(bank.accounted(p,y,[0.]*4)-bank.accounted(p,s.bank_state,[0.]*4),100.)
        self.assertAlmostEqual(bank.mass_accounted(p,y)-bank.mass_accounted(p,s.bank_state),.01)

    def test_short_shared_runtime_refinement(self):
        m,s,fixed=self.fixture(True);env=e.Environment(m.mechanical,());ends=[]
        for tol in (1e-7,1e-8):
            end,row=stiff.advance(m,env,h.State(s),.0001,fixed=fixed,clutch_capacity=0.,brake_capacity=None,isolated=True,tolerance=tol,maximum_step=.00005)
            self.assertTrue(row['completed_interval']);self.assertLess(abs(row['energy_error_J']),1e-6)
            self.assertLess(row['pneumatic_mass_error_kg'],1e-10);ends.append(end.drive)
            self.assertGreater(end.drive.bank_state[-1],0.);self.assertGreater(end.drive.bank_state[-2],0.)
        np.testing.assert_allclose(ends[0].bank_state,ends[1].bank_state,rtol=0.,atol=1e-6)


if __name__=='__main__':unittest.main()
