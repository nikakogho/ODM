"""Finite body ownership through the actual shared bank and drive runtime."""
from dataclasses import replace, asdict
import json
import unittest
import numpy as np
from scripts import n10_caliper_bank as bank, n10_caliper_body_heat as body
from scripts import test_n10_gas_wall as wall_fixture, n10_service_actuation as act, variational_restart as restart
from scripts import n05_stiff_interval as stiff
from experiments import variational_electrical as drive, variational_hybrid as hybrid, variational_environment as environment


class Tests(unittest.TestCase):
    def fixture(self):
        m, s, fixed = wall_fixture.Tests().fixture()
        p = replace(m.caliper_bank, bodies=body.Parameters((100., 200., 300., 400.), (.1, .2, .3, .4)))
        return replace(m, caliper_bank=p), replace(s, bank_state=(*s.bank_state, 10., -20., 30., -40., 0.)), fixed

    def test_selected_bank_equals_independent_adapter(self):
        m, s, _ = self.fixture(); p = m.caliper_bank
        rate, meta = bank.evaluate(p, s.bank_state, s.bank_controls, 50., drive.bank_gravity(m,s.q))
        expected, detail = body.evaluate(p.bodies,replace(p,bodies=None),s.bank_state,s.bank_controls,50.,drive.bank_gravity(m,s.q))
        np.testing.assert_array_equal(rate, expected)
        np.testing.assert_array_equal(meta['caliper_body_temperature_K'],detail['caliper_body_temperature_K'])
        self.assertEqual(bank.accounted(p,s.bank_state,drive.bank_gravity(m,s.q)),body.accounted(p.bodies,replace(p,bodies=None),s.bank_state,drive.bank_gravity(m,s.q)))
        with self.assertRaises(ValueError):body.evaluate(p.bodies,p,s.bank_state,s.bank_controls,50.,[0.]*4)

    def test_common_rhs_energy_mass_layout_and_signed_exports(self):
        m,s,fixed=self.fixture();p=m.caliper_bank
        y,rhs,finish=drive.interval(m,s,brake_capacity=None,fixed=fixed);rate=rhs(y)
        expected,_=bank.evaluate(p,s.bank_state,s.bank_controls,50.,drive.bank_gravity(m,s.q))
        np.testing.assert_array_equal(rate[-p.size:],expected)
        for eps in (1e-7,3e-8):
            plus,minus=finish(y+eps*rate,0.,check=False),finish(y-eps*rate,0.,check=False)
            self.assertAlmostEqual((drive.accounted(m,plus)-drive.accounted(m,minus))/(2*eps),0.,delta=3e-4)
            self.assertAlmostEqual((bank.mass_accounted(p,plus.bank_state)-bank.mass_accounted(p,minus.bank_state))/(2*eps),0.,delta=1e-9)
        start=len(y)-p.size; positive=rhs.ledger_indices[list(rhs.ledger_positive_indices)]
        self.assertIn(start+p.valve_end+2,positive)
        for index in (p.wall_start+2,p.size-1):
            self.assertIn(start+index,rhs.ledger_indices);self.assertNotIn(start+index,positive)
        for index in range(p.body_start,p.size-1):self.assertNotIn(start+index,rhs.ledger_indices)
        self.assertEqual(finish(y,0.),s)

    def test_strict_restart_all_body_channels_and_next_rhs(self):
        m,s,fixed=self.fixture();env=environment.Environment(m.mechanical,())
        schedule=[dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=None,isolated=True,**act.commands(m,s))]
        packet=restart.pack(m,env,hybrid.State(s),schedule,dt=1e-6,energy_reference=drive.accounted(m,s))
        mm,ee,ss,*_=restart.unpack(json.dumps(packet));self.assertEqual((mm,ee,ss),(m,env,hybrid.State(s)))
        y,rhs,_=drive.interval(m,s,brake_capacity=None,fixed=fixed)
        z,rr,_=drive.interval(mm,ss.drive,brake_capacity=None,fixed=fixed)
        np.testing.assert_array_equal(rhs(y),rr(z))
        raw=asdict(m.caliper_bank);raw=json.loads(json.dumps(raw));raw.pop('bodies')
        with self.assertRaisesRegex(ValueError,'Exact caliper-bank'):restart.restore(bank.Parameters(),raw)

    def test_all_optional_layouts_and_initial_ambient(self):
        source=wall_fixture.Tests().fixture()[0].caliper_bank
        for walls in (None,source.walls):
            for relief in (None,source.relief):
                for count in (1,2,4):
                    pp=replace(source,supply=replace(source.supply,count=count),active_calipers=tuple(range(count)),piston_axes_local=((0.,1.,0.),)*count,walls=walls,relief=relief)
                    p=replace(pp,bodies=body.Parameters((100.,)*count,(0.,)*count))
                    old=bank.initial(pp,[0.]*count);new=bank.initial(p,[0.]*count)
                    np.testing.assert_array_equal(new[:pp.size],old)
                    np.testing.assert_array_equal(new[pp.size:],np.zeros(count+1))
                    self.assertEqual(p.size,pp.size+count+1)
                    bank.validate(p,new,(bank.supply.gas.Control(),)*count)
                    self.assertEqual(bank.mass_accounted(pp,old),bank.mass_accounted(p,new))
                    self.assertEqual(bank.accounted(pp,old,[0.]*count),bank.accounted(p,new,[0.]*count))
        with self.assertRaises(ValueError):replace(source,bodies=body.Parameters((1.,),(0.,)))
        m,s,_=self.fixture();bad=list(s.bank_state);bad[m.caliper_bank.body_start]=-1e9
        with self.assertRaises(ValueError):bank.validate(m.caliper_bank,bad,s.bank_controls)

    def test_actual_short_thermal_motion_refinement_and_restart(self):
        m,s,fixed=self.fixture();env=environment.Environment(m.mechanical,());ends=[]
        for tolerance in (1e-7,1e-8):
            first,row=stiff.advance(m,env,hybrid.State(s),.0001,fixed=fixed,clutch_capacity=0.,brake_capacity=None,
                isolated=True,tolerance=tolerance,maximum_step=.00005 if tolerance==1e-7 else .000025,mechanical_jacobian='fixed-bank')
            self.assertTrue(row['completed_interval']);self.assertLess(abs(row['energy_error_J']),1e-6)
            self.assertLess(row['pneumatic_mass_error_kg'],1e-10)
            command=dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=None,isolated=True,**act.commands(m,first.drive))
            packet=restart.pack(m,env,first,[command],dt=1e-6,energy_reference=drive.accounted(m,s))
            mm,ee,restored,*_=restart.unpack(json.dumps(packet))
            kw=dict(fixed=fixed,clutch_capacity=0.,brake_capacity=None,isolated=True,tolerance=tolerance,
                maximum_step=.00005 if tolerance==1e-7 else .000025,mechanical_jacobian='fixed-bank')
            end,detail=stiff.advance(m,env,first,.0001,**kw)
            replay,_=stiff.advance(mm,ee,restored,.0001,**kw)
            self.assertEqual(end,replay);self.assertTrue(detail['completed_interval'])
            self.assertLess(abs(detail['energy_error_J']),1e-6)
            self.assertLess(abs(drive.accounted(m,end.drive)-drive.accounted(m,s)),1e-6)
            self.assertNotEqual(end.drive.bank_state[m.caliper_bank.body_start],s.bank_state[m.caliper_bank.body_start])
            ends.append(end.drive)
        np.testing.assert_allclose(ends[0].bank_state,ends[1].bank_state,atol=1e-6,rtol=0.)


if __name__=='__main__':unittest.main()
