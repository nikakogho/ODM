from dataclasses import replace
import unittest
import numpy as np
from scripts import test_n09_free_pose_cable_tangent as fixture
from scripts import n09_free_pose_structured as structured,n09_free_pose_cable_tangent as cable


class Tests(unittest.TestCase):
    def test_decomposition_is_same_acceleration_for_free_rotations_and_shafts(self):
        for mode in ('both','brake'):
            m,e,s=fixture.Tests().fixture();q=np.array(s.q);v=np.array(s.v)
            q[m.mechanical.size-5:m.mechanical.size-2]=[.08,-.02,.05]
            if mode=='brake':v[-1]=.02
            s=replace(s,mode=mode,q=tuple(q),v=tuple(v));d=structured.Derivative(m,e,s,(),(120.,145.))
            I,M=d.inertia(q,v);F=cable.blocks(m,e,q,v)[0];acc=np.linalg.solve(M,I+d.force(q,v,s.circuit[0])+F[d.active])
            actual=d.physical(d.origin)[d.n:2*d.n]
            np.testing.assert_allclose(acc,actual,atol=2e-6,rtol=2e-8)

    def test_omitted_inertia_columns_are_zero_on_held_material_subspace(self):
        m,e,s=fixture.Tests().fixture();q=np.array(s.q);q[m.mechanical.size-5:m.mechanical.size-2]=[-.03,.07,.04];s=replace(s,q=tuple(q))
        d=structured.Derivative(m,e,s,(),(120.,145.));v=np.array(s.v);I,M=d.inertia(q,v)
        for index in d.active:
            delta=np.zeros_like(q);delta[index]=1e-5
            if index not in d.position_dependencies:
                ip,mp=d.inertia(q+delta,v);im,mm=d.inertia(q-delta,v)
                np.testing.assert_allclose(ip,im,atol=2e-8,rtol=1e-10)
                np.testing.assert_allclose(mp,mm,atol=2e-10,rtol=1e-10)
            if index not in d.velocity_dependencies:
                ip,_=d.inertia(q,v+delta);im,_=d.inertia(q,v-delta)
                np.testing.assert_allclose(ip,im,atol=2e-8,rtol=1e-10)

    def test_scope_guards(self):
        m,e,s=fixture.Tests().fixture()
        for changed in (replace(s,mode='free'),replace(s,isolated=False)):
            with self.assertRaises(ValueError):structured.Derivative(m,e,changed,(),(120.,145.))


if __name__=='__main__':unittest.main()
