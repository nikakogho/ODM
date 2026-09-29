import unittest
import numpy as np
from scripts import n09_supported_stress as stress


class Tests(unittest.TestCase):
    def test_free_derivative_interval_matches_and_rejects_held_scope(self):
        _,m,e,s,fixed,_,_=stress.fixture('brake_release',2)
        kwargs=dict(fixed=fixed,isolated=True,clutch_capacity=0.,brake_capacity=0.,tolerance=1e-8)
        a,ra=stress.stiff.advance(m,e,s,.0001,mechanical_jacobian='finite',**kwargs)
        b,rb=stress.stiff.advance(m,e,s,.0001,mechanical_jacobian='free',**kwargs)
        for key in ('q','v','circuit'):np.testing.assert_allclose(getattr(a.drive,key),getattr(b.drive,key),atol=1e-7,rtol=0)
        self.assertEqual(rb['mechanical_jacobian'],'free')
        self.assertGreater(rb['evaluation_counts_including_retries']['mechanics'],0)
        _,row=stress.stiff.advance(m,e,s,.00001,fixed=fixed,isolated=True,mechanical_jacobian='free')
        self.assertEqual(row['mechanical_jacobian'],'finite')

    def test_held_derivative_matches_interval_and_falls_back_when_released(self):
        _,m,e,s,fixed,_,caps=stress.fixture('stop',2)
        kwargs=dict(fixed=fixed,isolated=True,clutch_capacity=caps[0],brake_capacity=caps[1],tolerance=1e-8)
        a,ra=stress.stiff.advance(m,e,s,.001,mechanical_jacobian='finite',**kwargs)
        b,rb=stress.stiff.advance(m,e,s,.001,mechanical_jacobian='held',**kwargs)
        for key in ('q','v','circuit'):np.testing.assert_allclose(getattr(a.drive,key),getattr(b.drive,key),atol=1e-7,rtol=0)
        self.assertEqual(rb['mechanical_jacobian'],'held')
        _,rr=stress.stiff.advance(m,e,s,.00001,fixed=fixed,isolated=True,clutch_capacity=0.,brake_capacity=0.,mechanical_jacobian='held')
        self.assertEqual(rr['mechanical_jacobian'],'finite')

    def test_rates_only_match_full_owned_rhs_and_preserve_reactions(self):
        for kind in ('stop','brake_release'):
            _,m,e,s,fixed,_,caps=stress.fixture(kind,2)
            mode='free' if kind=='brake_release' else 'both'
            from dataclasses import replace
            s=replace(s,drive=replace(s.drive,mode=mode))
            origin,rhs,_=stress.a.d.interval(m,s.drive,environment=e,fixed=fixed,isolated=True,_event_probe=True)
            full=rhs(origin);reactions=rhs.last_reactions.copy();n=rhs.coordinate_count
            np.testing.assert_array_equal(rhs.ledger_rates(origin),full[2*n+3:])
            self.assertEqual(reactions,rhs.last_reactions)

    def test_legacy_and_global_ledger_keep_same_physical_solution(self):
        _,m,e,s,fixed,_,caps=stress.fixture('stop',2)
        kwargs=dict(fixed=fixed,isolated=True,clutch_capacity=caps[0],brake_capacity=caps[1],tolerance=1e-8)
        old,ro=stress.stiff.advance(m,e,s,.001,ledger_method='legacy',**kwargs)
        new,rn=stress.stiff.advance(m,e,s,.001,ledger_method='global',**kwargs)
        np.testing.assert_array_equal(old.drive.q,new.drive.q);np.testing.assert_array_equal(old.drive.v,new.drive.v)
        np.testing.assert_allclose(old.drive.circuit,new.drive.circuit,atol=1e-10,rtol=0)
        self.assertAlmostEqual(old.drive.environment_heat,new.drive.environment_heat,delta=1e-10)
        self.assertLess(max(rn['heat_quadrature']['estimated_error_J']),1e-9)


if __name__=='__main__':unittest.main()
