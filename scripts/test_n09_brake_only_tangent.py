from dataclasses import replace
import unittest
import numpy as np
from scripts import n09_direct_initial as initial,n09_brake_only_tangent as tangent,physical_increment_jacobian as numerical,n05_stiff_interval as stiff


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _,cls.m,cls.e,s,cls.fixed,_=initial.fixture(8);v=np.array(s.drive.v);v[-2]=-.01;v[-1]=.004
        circuit=(.03,*s.drive.circuit[1:]);cls.s=replace(s,drive=replace(s.drive,v=tuple(v),circuit=circuit,mode='brake',isolated=True),modes=(2,0))

    def test_full_block_matches_rhs_except_declared_one_way_heat_row(self):
        m,e,s,fixed=self.m,self.e,self.s,self.fixed;p=tangent.Prepared(m,e,s.drive,fixed)
        origin,rhs,_=initial.a.d.interval(m,s.drive,environment=e,fixed=fixed,isolated=True,clutch_capacity=0.,brake_capacity=145.,_event_probe=True)
        J=p.evaluate(m,e,s.drive,fixed,False);ref=numerical.evaluate(lambda t,z:rhs(origin+z),0.,np.zeros_like(origin),origin,1e-7)
        np.testing.assert_allclose(J[:-1],ref[:-1],atol=1.,rtol=2e-5)
        self.assertLess(np.linalg.norm(J[:-1]-ref[:-1])/np.linalg.norm(ref[:-1]),1e-6)
        np.testing.assert_array_equal(J[-1],0.)

    def test_free_gear_phase_and_fixed_frame_guards(self):
        p=tangent.Prepared(self.m,self.e,self.s.drive,self.fixed);q=np.array(self.s.drive.q);q[-1]+=.02
        p.evaluate(self.m,self.e,replace(self.s.drive,q=tuple(q)),self.fixed,False)
        q[3]+=.001
        with self.assertRaises(ValueError):p.evaluate(self.m,self.e,replace(self.s.drive,q=tuple(q)),self.fixed,False)
        for state,fixed in [(replace(self.s.drive,mode='both'),self.fixed),(replace(self.s.drive,isolated=False),self.fixed),
            (self.s.drive,tuple(i for i in self.fixed if i!=3))]:
            with self.assertRaises(ValueError):tangent.Prepared(self.m,self.e,state,fixed)

    def test_interval_matches_finite_method_without_heat_gate_change(self):
        kw=dict(fixed=self.fixed,isolated=True,clutch_capacity=0.,brake_capacity=145.,tolerance=1e-6,maximum_step=.0002)
        slow,a=stiff.advance(self.m,self.e,self.s,.001,mechanical_jacobian='finite',**kw)
        fast,b=stiff.advance(self.m,self.e,self.s,.001,mechanical_jacobian='brake-only-local',**kw)
        self.assertIsNone(a['event']);self.assertIsNone(b['event'])
        self.assertEqual(b['mechanical_jacobian'],'brake-only-local')
        for key in ('q','v','circuit'):np.testing.assert_allclose(getattr(slow.drive,key),getattr(fast.drive,key),atol=2e-6,rtol=0.)
        self.assertLess(abs(slow.drive.environment_heat-fast.drive.environment_heat),1e-7)
        self.assertLess(b['heat_quadrature_correction_J'],1e-5)


if __name__=='__main__':unittest.main()
