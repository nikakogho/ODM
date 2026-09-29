import unittest
from dataclasses import replace
import numpy as np
from scripts import n09_transport as t,n08_fixed_material as fixed
from experiments import variational_winding as w,variational_ports as ports


class Tests(unittest.TestCase):
    def test_explicit_option_matches_owned_implicit_limit_and_is_bounded(self):
        x=t.run('straight_payout',1,duration=.0001,maximum_step=.00005)
        y=t.run('straight_payout',1,duration=.0001,maximum_step=.00005,integration_method='DOP853')
        self.assertTrue(y['passed']);self.assertEqual(y['mechanical_jacobian'],'not_used');self.assertEqual(y['solver']['njev'],0)
        for a,b in zip(x['samples'],y['samples']):
            np.testing.assert_allclose(a['q'],b['q'],atol=1e-8,rtol=0);np.testing.assert_allclose(a['v'],b['v'],atol=1e-8,rtol=0)
        with self.assertRaises(ValueError):t.run('straight_payout',1,integration_method='DOP853',maximum_step=.001)
        with self.assertRaises(ValueError):t.run('straight_payout',1,integration_method='DOP853',maximum_step=.00005,mechanical_jacobian='free')

    def test_fixture_ownership_support_and_material_rate(self):
        for kind in t.KINDS:
            config,m,env,state,locks,report=t.fixture(kind,4)
            q=np.array(state.drive.q);v=np.array(state.drive.v)
            self.assertEqual(state.drive.mode,'free');self.assertTrue(state.drive.isolated)
            np.testing.assert_array_equal(v[list(locks)],0.)
            self.assertNotIn(6,locks);self.assertNotIn(m.mechanical.size-1,locks)
            self.assertAlmostEqual(report['total_mass_kg'],165.854012404,places=7)
            self.assertEqual(v[6],.5 if kind.endswith('payout') else -.5)
            self.assertEqual(q[6],8.)

    def test_material_velocity_in_straight_transport_is_uniform(self):
        for n in (1,4,16):
            _,m,env,state,_,_=t.fixture('straight_payout',n);mm=m.mechanical
            q=np.array(state.drive.q);v=np.array(state.drive.v);points,maps=w.kinematics(mm,q)[3:]
            for i in range(n):
                for z in (.2,.6,.9):
                    M=(1-z)*maps[i]+z*maps[i+1];M[:,6]+=(1-(i+z)/n)*(points[i+1]-points[i])/(q[6]/n)
                    np.testing.assert_allclose(M@v,[.5,0.,0.],atol=1e-13)

    def test_independent_uniform_transport_effective_mass(self):
        for n in (1,4,16):
            _,m,env,state,_,_=t.fixture('straight_payout',n);mm=m.mechanical
            q=np.array(state.drive.q);v=np.array(state.drive.v);u=v[6];S=mm.total_length-q[6]
            alpha=mm.diameter**2/(4*mm.width*mm.packing);r2=mm.core_radius**2+alpha*S
            stored_J=mm.density*(mm.core_radius**2*S+.5*alpha*S*S)
            expected=(mm.drum_axial_inertia+stored_J)/r2+mm.density*q[6]+mm.hook_mass
            self.assertAlmostEqual(v@w.mass(mm,q)@v/u**2,expected,places=10)
            self.assertAlmostEqual(2*w.kinetic(mm,q,v)/u**2,expected,places=10)

    def test_main_rhs_matches_uncompiled_oracle_on_curved_state(self):
        _,m,env,state,locks,_=t.fixture('curved_payout',2)
        y,f,_=t.a.d.interval(m,state.drive,isolated=True,environment=env,fixed=locks)
        yr,fr,_=t.a.d.interval(replace(m,numerical_backend='reference'),state.drive,isolated=True,environment=env,fixed=locks)
        np.testing.assert_array_equal(y,yr);np.testing.assert_allclose(f(y),fr(yr),rtol=1e-9,atol=2e-7)

    def test_fixed_material_limit_matches_independent_mass_solve(self):
        # No carrier motion, locked actual drum port, same consistent material mass.
        n=4;mm=w.Model(cells=n,ea=250000.,hook_mass=.8,outlet=(0.,0.,0.));q,v=w.initial(mm,length=8.,stretch=1.002)
        q[8]+=.002;constraints=ports.Sticking(mm,q,v,brake=True,fixed=tuple(range(6)))
        acc=constraints.response(constraints.q,constraints.v,np.zeros(mm.size),'compiled')[0]
        full=constraints.mapping(constraints.q)@acc
        points=w.kinematics(mm,q)[3];size=points.size;origin=np.r_[points.ravel(),np.zeros(size+8)]
        d,o=fixed.inertia(n,8.,mm.density,(mm.dry_mass+mm.density*(mm.total_length-8.),.8))
        # Reverse reference so its fixed-last option locks the carrier endpoint.
        dr,off=d[::-1].copy(),o[::-1].copy();rev=np.r_[points[::-1].ravel(),np.zeros(size+8)]
        dy,*_=fixed.evaluate(np.zeros_like(rev),rev,dr,off,2.,mm.ea,0.,np.zeros(3),np.zeros((2,3)),True)
        expected=dy[size:2*size].reshape(n+1,3)[::-1][1:].ravel()
        np.testing.assert_allclose(full[7:7+3*n],expected,rtol=1e-10,atol=1e-7)

    def test_small_run_has_actual_output_force_and_no_false_qualification(self):
        r=t.run('straight_payout',1,duration=.0001,maximum_step=.00005)
        self.assertTrue(r['passed']);self.assertEqual(len(r['samples']),101)
        self.assertEqual(len(r['samples'][-1]['endpoint_cable_force_N']),3)
        self.assertIn('no mesh/time/mission qualification',r['scope'])

    def test_invalid_inputs(self):
        for kind,n in (('unknown',4),('curved_payout',0),('curved_payout',True)):
            with self.assertRaises(ValueError):t.fixture(kind,n)
        with self.assertRaises(ValueError):t.run('straight_payout',4,duration=0.)

    def test_pickup_differs_from_slack_translation(self):
        _,m,env,s,_,_=t.fixture('slack_pickup',8)
        hook=7+3*(m.mechanical.cells-1)
        self.assertEqual(s.drive.v[6],-.5);np.testing.assert_array_equal(s.drive.v[hook:hook+3],0.)
        _,_,_,translated,_,_=t.fixture('slack_retrieval',8)
        self.assertEqual(translated.drive.v[hook],-.5)

    def test_viscosity_is_explicit_physical_input(self):
        _,m,env,s,_,_=t.fixture('curved_payout',4,viscosity=20.)
        self.assertEqual(env.dissipation.strain_viscosity,20.)
        for value in (-1.,float('nan'),101.):
            with self.assertRaises(ValueError):t.fixture('curved_payout',4,viscosity=value)
        with self.assertRaises(ValueError):t.run('curved_payout',4,jacobian_step=0.)


if __name__=='__main__':unittest.main()
