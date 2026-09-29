from dataclasses import replace
import unittest
import numpy as np
from scripts import n04_model as a,n09_direct_package as package,n09_free_error_scales as scale


class Tests(unittest.TestCase):
    def test_units_refinement_and_both_supported_shaft_modes(self):
        m,e,state,_=a.build(package.reference(8))
        for mode in ('both','brake'):
            s=replace(state.drive,mode=mode);n=m.mechanical.size-(2 if mode=='both' else 1);origin=np.zeros(2*n+13)
            x=scale.allocate(m,e,s,(),origin,1e-6);fine=scale.allocate(m,e,s,(),origin,1e-7)
            np.testing.assert_allclose(fine,x/10,rtol=1e-15)
            np.testing.assert_array_equal(x[:n],np.full(n,1e-8));np.testing.assert_array_equal(x[2*n:],np.full(13,1e-8))
            self.assertEqual(np.count_nonzero(x[n:2*n]>1e-6),1)
            self.assertAlmostEqual(max(x[n:2*n]),1e-4)

    def test_rejects_unqualified_scopes_and_layout(self):
        m,e,state,_=a.build(package.reference(8));s=replace(state.drive,mode='both');origin=np.zeros(2*(m.mechanical.size-2)+13)
        for env,drive,fixed,y,tol in [(e,replace(s,mode='free'),(),origin,1e-6),(e,s,(0,),origin,1e-6),
            (e,s,(),origin[:-1],1e-6),(e,s,(),origin,1e-5),(object(),s,(),origin,1e-6)]:
            with self.assertRaises(ValueError):scale.allocate(m,env,drive,fixed,y,tol)


if __name__=='__main__':unittest.main()
