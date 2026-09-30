from dataclasses import replace
import unittest
from scripts import run_n10_service as service,n10_service_guards as a


class Tests(unittest.TestCase):
    def test_release_requires_actual_clearance_and_open_mode(self):
        m,env,s,fixed,_=service.fixture()
        self.assertFalse(a.release_ready(m,s)['passed'])
        gas=list(s.drive.pneumatic_state);gas[4]=.001
        released=replace(s,drive=replace(s.drive,pneumatic_state=tuple(gas)),modes=(0,2))
        self.assertTrue(a.release_ready(m,released)['passed'])
        self.assertFalse(a.release_ready(m,replace(released,modes=(0,0)))['passed'])
        gas[4]=1e-7
        self.assertFalse(a.release_ready(m,replace(released,drive=replace(released.drive,pneumatic_state=tuple(gas))))['passed'])

    def test_independent_hold_guard_preserves_physical_state(self):
        m,env,s,fixed,_=service.fixture();before=repr(s)
        row=a.isolation_ready(m,env,s,fixed)
        self.assertTrue(row['passed']);self.assertGreater(abs(row['proposed_brake_reaction_Nm']),60.)
        self.assertEqual(repr(s),before)

    def test_current_mesh_slip_and_missing_capacity_each_inhibit(self):
        m,env,s,fixed,_=service.fixture()
        for kind in ('current','mesh','slip','mode','capacity'):
            changed=s
            if kind=='current':
                c=list(s.drive.circuit);c[0]=2.;changed=replace(s,drive=replace(s.drive,circuit=tuple(c)))
            elif kind=='mesh':
                q=list(s.drive.q);q[-2]+=.1;changed=replace(s,drive=replace(s.drive,q=tuple(q)))
            elif kind=='slip':
                v=list(s.drive.v);v[6]=.001;changed=replace(s,drive=replace(s.drive,v=tuple(v)))
            elif kind=='mode':changed=replace(s,modes=(0,2))
            else:
                y=list(s.drive.pneumatic_state);y[4]=.001;changed=replace(s,drive=replace(s.drive,pneumatic_state=tuple(y)))
            self.assertFalse(a.isolation_ready(m,env,changed,fixed)['passed'],kind)

    def test_weak_brake_cannot_borrow_motor_holding(self):
        m,env,s,fixed,_=service.fixture();m=replace(m,pneumatic=replace(m.pneumatic,friction_coefficient=.05))
        self.assertFalse(a.isolation_ready(m,env,s,fixed)['passed'])

    def test_brake_transfer_is_checked_before_motor_unloading(self):
        m,env,s,fixed,_=service.fixture();c=list(s.drive.circuit);c[0]=-40.
        s=replace(s,drive=replace(s.drive,circuit=tuple(c)))
        self.assertTrue(a.holding_ready(m,env,s,fixed)['passed'])
        self.assertFalse(a.isolation_ready(m,env,s,fixed)['passed'])
        self.assertFalse(a.holding_ready(m,env,replace(s,modes=(0,2)),fixed)['passed'])


if __name__=='__main__':unittest.main()
