import unittest
from dataclasses import replace
import numpy as np
from scripts import n09_direct_package as package,n04_model as a,n09_brake_error_scales as scale


class Tests(unittest.TestCase):
    def test_units_refinement_and_scope(self):
        m,e,s,_=a.build(package.reference(8));mm=m.mechanical
        s=replace(s,drive=replace(s.drive,mode='brake',isolated=True),modes=(2,0))
        fixed=(0,2,3,4,5,mm.size-8,mm.size-6,mm.size-5,mm.size-4,mm.size-3)
        y,rhs,_=a.d.interval(m,s.drive,environment=e,fixed=fixed,isolated=True,clutch_capacity=0.,brake_capacity=145.)
        atol=scale.allocate(m,e,s.drive,fixed,y,1e-6);fine=scale.allocate(m,e,s.drive,fixed,y,1e-7);n=rhs.coordinate_count
        active=scale.ports.Sticking(mm,np.asarray(s.drive.q),np.asarray(s.drive.v),brake=True,clutch=False,fixed=fixed).active
        np.testing.assert_allclose(fine,atol/10,rtol=1e-15)
        np.testing.assert_array_equal(atol[:n],np.full(n,1e-8));np.testing.assert_array_equal(atol[2*n:],np.full(13,1e-8))
        self.assertEqual(atol[n+list(active).index(mm.guide_index)],.001)
        for state,f in [(replace(s.drive,mode='free'),fixed),(s.drive,()),(replace(s.drive,isolated=False),fixed)]:
            with self.assertRaises(ValueError):scale.allocate(m,e,state,f,y,1e-6)
        with self.assertRaises(ValueError):scale.allocate(m,e,s.drive,fixed,y[:-1],1e-6)


if __name__=='__main__':unittest.main()
