"""Owned supported-bank joins into the existing electrical/hybrid runtime."""
from dataclasses import replace,asdict
import json,unittest
import numpy as np
from experiments import variational_electrical as d,variational_winding as w,variational_hybrid as h,variational_environment as e
from scripts import n10_caliper_bank as bank,variational_restart as restart,n05_stiff_interval as stiff
from simulation.src.odm_sim.r30_winding_inputs import reference


class Tests(unittest.TestCase):
    def fixture(self):
        mm=w.Model(cells=1,ea=100.);m=d.Model(mm,d.electrical.from_inputs(reference()),caliper_bank=bank.Parameters())
        s=replace(d.initial(m),isolated=True,bank_controls=(d.pneumatic_law.Control(release=True),)*4)
        return m,s,tuple(range(6))

    def test_bank_rhs_is_exact_independent_port_and_draws_common_bus(self):
        m,s,fixed=self.fixture();y,rhs,finish=d.interval(m,s,brake_capacity=None,fixed=fixed);rate=rhs(y);n=rhs.coordinate_count
        expected,meta=bank.evaluate(m.caliper_bank,s.bank_state,s.bank_controls,s.circuit[1],d.bank_gravity(m,s.q))
        np.testing.assert_array_equal(rate[-m.caliper_bank.size:],expected);self.assertEqual(finish(y,0.),s)
        old=replace(m,caliper_bank=None);ss=replace(s,bank_state=(),bank_controls=());z,prior,_=d.interval(old,ss,brake_capacity=0.,fixed=fixed);before=prior(z)
        self.assertAlmostEqual(rate[2*n+1]-before[2*n+1],-meta['pilot_power_W']/(s.circuit[1]*m.electrical.gear.circuit.bus_capacity))
        self.assertEqual(len(y)-len(z),m.caliper_bank.size)

    def test_no_duplicate_battery_and_complete_energy_identity(self):
        m,s,fixed=self.fixture();y,rhs,finish=d.interval(m,s,brake_capacity=None,fixed=fixed);rate=rhs(y);eps=1e-7
        derivative=(d.accounted(m,finish(y+eps*rate,0.,check=False))-d.accounted(m,finish(y-eps*rate,0.,check=False)))/(2*eps)
        self.assertAlmostEqual(derivative,0.,delta=2e-4)
        empty=replace(m,caliper_bank=None);old=replace(s,bank_state=(),bank_controls=())
        self.assertAlmostEqual(d.accounted(m,s)-d.accounted(empty,old),bank.accounted(m.caliper_bank,s.bank_state,d.bank_gravity(m,s.q)),delta=1e-8)

    def test_actual_capacity_uses_only_active_calipers(self):
        m,s,fixed=self.fixture();cap=d.capacity_limits(m,s.thermal_energy,(0.,None),bank=s.bank_state)[1]
        self.assertEqual(cap,bank.capacity(m.caliper_bank,s.bank_state))
        y=list(s.bank_state);y[7]=y[15]=.001
        self.assertEqual(d.capacity_limits(m,(),(0.,None),bank=y)[1],0.)
        self.assertEqual(h.select(m,replace(s,bank_state=tuple(y)),(0.,None),fixed=fixed)[1],2)
        with self.assertRaises(ValueError):d.capacity_limits(m,(),(0.,145.),bank=y)

    def test_complete_restart_and_next_step(self):
        m,s,fixed=self.fixture();m=replace(m,caliper_bank=replace(m.caliper_bank,maximum_gauge_pressure_Pa=700000.,minimum_release_gauge_pressure_Pa=590000.));s=d.step(m,s,1e-6,brake_capacity=None,fixed=fixed);env=e.Environment(m.mechanical,())
        command=dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=None,isolated=True,bank_controls=[asdict(c) for c in s.bank_controls],bank_regulator_fault='healthy')
        packed=restart.pack(m,env,h.State(s),[command],dt=1e-6,energy_reference=d.accounted(m,s));mm,ee,ss,*_=restart.unpack(json.dumps(packed))
        self.assertEqual((mm,ee,ss),(m,env,h.State(s)))
        self.assertEqual(d.step(m,s,1e-6,brake_capacity=None,fixed=fixed),d.step(mm,ss.drive,1e-6,brake_capacity=None,fixed=fixed))

    def test_ledger_and_gravity_do_not_duplicate_mass(self):
        m,s,fixed=self.fixture();y,rhs,_=d.interval(m,s,brake_capacity=None,fixed=fixed)
        self.assertEqual(len(rhs.ledger_indices),27);self.assertEqual(len(set(rhs.ledger_indices)),27)
        np.testing.assert_array_equal(rhs.ledger_rates(y),rhs(y)[rhs.ledger_indices])
        start=len(y)-m.caliper_bank.size
        self.assertTrue(all(start+j not in rhs.ledger_indices for i in range(4) for j in (5+8*i,7+8*i,8+8*i,9+8*i)))

    def test_moving_flow_and_duplicate_owners_rejected(self):
        m,s,fixed=self.fixture()
        with self.assertRaises(ValueError):d.interval(m,s,brake_capacity=None)
        with self.assertRaises(ValueError):replace(m,pneumatic=d.pneumatic_law.Brake())
        with self.assertRaises(ValueError):d.validate(m,replace(s,bank_controls=s.bank_controls[:-1]))
        with self.assertRaises(ValueError):d.validate(replace(m,caliper_bank=None),s)

    def test_short_stiff_join_preserves_mass_energy_and_refinement(self):
        m,s,fixed=self.fixture();env=e.Environment(m.mechanical,());ends=[]
        for tol in (1e-7,1e-8):
            end,row=stiff.advance(m,env,h.State(s),.002,fixed=fixed,clutch_capacity=0.,brake_capacity=None,isolated=True,tolerance=tol,maximum_step=.0002)
            self.assertTrue(row['completed_interval']);self.assertLess(abs(row['energy_error_J']),1e-6);self.assertLess(row['pneumatic_mass_error_kg'],1e-10);ends.append(end.drive)
        np.testing.assert_allclose(ends[0].bank_state,ends[1].bank_state,rtol=0.,atol=1e-6)
        self.assertLess(ends[1].circuit[1],s.circuit[1])

    def test_inlet_pressure_stops_even_with_all_caliper_valves_closed(self):
        m,s,fixed=self.fixture();p=m.caliper_bank;g=p.supply.caliper;y=np.array(s.bank_state)
        y[3]=(g.ambient_pressure+p.maximum_gauge_pressure_Pa-1)*g.reservoir_volume/(g.gamma-1);y[4]=1.
        s=replace(s,bank_state=tuple(y),bank_controls=(d.pneumatic_law.Control(),)*4,bank_regulator_fault='open')
        env=e.Environment(m.mechanical,());end,row=stiff.advance(m,env,h.State(s),.002,fixed=fixed,clutch_capacity=0.,brake_capacity=None,isolated=True,tolerance=1e-8)
        self.assertEqual(row['event'],'bank_manifold_overpressure');self.assertFalse(row['completed_interval'])
        self.assertLess(row['duration_s'],.002);self.assertLess(abs(bank.pressure_margins(p,end.drive.bank_state)[0]),1e-6)
        self.assertTrue(all(bank.pressure_margins(p,end.drive.bank_state)[1:]>1e5))
        self.assertLess(abs(row['energy_error_J']),1e-6)
        with self.assertRaisesRegex(ValueError,'pressure boundary'):stiff.advance(m,env,end,.001,fixed=fixed,clutch_capacity=0.,brake_capacity=None,isolated=True)


if __name__=='__main__':unittest.main()
