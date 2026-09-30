from dataclasses import replace
import unittest
import numpy as np
from work import n09_swivel_loaded_initial as initial,n09_swivel_held_jacobian as fast
from scripts import n05_stiff_interval as stiff


class SwivelHeldCandidate(unittest.TestCase):
    def test_conservative_force_matches_independent_potential_derivatives(self):
        c,m,e,s,fixed,r=initial.seed(contact_cells=8,free_cells=4);mm=m.mechanical
        for angle in (-.4,0.,.4):
            q=np.array(s.drive.q);q[mm.swivel_index]=angle
            force=fast.conservative.py_func(mm,q)
            for index in (1,7,8,9,25,26,27,mm.size-7,mm.swivel_index):
                z=q.astype(complex);z[index]+=1e-25j;expected=-initial.a.w.potential(mm,z).imag/1e-25
                self.assertAlmostEqual(force[index],expected,delta=1e-7)

    def test_scope_rejects_free_attitude_material_and_connected_drive(self):
        c,m,e,s,fixed,r=initial.seed(contact_cells=8,free_cells=4)
        for state,supports in ((s.drive,()),(replace(s.drive,mode='free'),fixed),(replace(s.drive,isolated=False),fixed)):
            with self.assertRaises(ValueError):fast.Prepared(m,e,state,supports)

    def test_temporary_derivative_hook_restored_after_exception(self):
        c,m,e,s,fixed,r=initial.seed(contact_cells=8,free_cells=4);old=stiff.jac.evaluate
        with self.assertRaisesRegex(RuntimeError,'deliberate'):
            with fast.installed(m,e,s,fixed):
                self.assertIsNot(stiff.jac.evaluate,old)
                raise RuntimeError('deliberate')
        self.assertIs(stiff.jac.evaluate,old)


if __name__=='__main__':unittest.main()
