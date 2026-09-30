import unittest
import numpy as np
from work import n09_swivel_loaded_initial as initial,n09_swivel_local_contact as local,n09_swivel_local_jacobian as fast,n09_swivel_held_jacobian as old
from scripts import n09_rolling_guide_kernel as port
from scripts.variational_dissipation import quadrature_rule


class Tests(unittest.TestCase):
    def test_incident_element_force_difference_matches_full_port(self):
        _,m,e,s,_,_=initial.seed(contact_cells=8,free_cells=4);mm=m.mechanical;q=np.array(s.drive.q);v=np.array(s.drive.v);nodes,weights=quadrature_rule(e.order)
        for angle,speed in ((0.,1.),(.002,-.4),(-.002,.4)):
            q[mm.swivel_index]=angle;v[mm.swivel_index]=speed
            for cell in (0,4,8,mm.cells-1):
                first,last=cell,min(mm.cells,cell+2);i=7+3*cell
                for kind in ('q','v'):
                    qp=q.copy();vp=v.copy();(qp if kind=='q' else vp)[i]+=1e-7
                    actual=local.force.py_func(mm,qp,vp,e.guide,nodes,weights,first,last)-local.force.py_func(mm,q,v,e.guide,nodes,weights,first,last)
                    expected=port.kernel.py_func(mm,qp,vp,e.guide,nodes,weights)[0]-port.kernel.py_func(mm,q,v,e.guide,nodes,weights)[0]
                    np.testing.assert_allclose(actual,expected,atol=2e-9,rtol=1e-8)
    def test_full_element_assembly_and_bearings(self):
        _,m,e,s,_,_=initial.seed(contact_cells=8,free_cells=4);mm=m.mechanical;q=np.array(s.drive.q);v=np.array(s.drive.v);v[mm.guide_index]=.3;v[mm.swivel_index]=-.2;nodes,weights=quadrature_rule(e.order)
        actual=local.force.py_func(mm,q,v,e.guide,nodes,weights,0,mm.cells)
        for index,b,mu,eps in ((mm.guide_index,e.guide.bearing_viscous,e.guide.bearing_coulomb,e.guide.bearing_speed_regularization),(mm.swivel_index,e.guide.swivel_viscous,e.guide.swivel_coulomb,e.guide.swivel_speed_regularization)):
            actual[index]-=b*v[index]+mu*np.tanh(v[index]/eps)
        expected=port.kernel.py_func(mm,q,v,e.guide,nodes,weights)[0]
        np.testing.assert_allclose(actual,expected,atol=1e-9,rtol=1e-12)
    def test_hook_restored_on_failure(self):
        original=old.Prepared
        with self.assertRaises(RuntimeError):
            with fast.installed():
                self.assertIs(old.Prepared,fast.Prepared);raise RuntimeError('test')
        self.assertIs(old.Prepared,original)


if __name__=='__main__':unittest.main()
