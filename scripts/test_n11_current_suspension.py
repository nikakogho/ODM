"""Current-inventory suspension is a conditional new input, never an old replay."""
import copy, unittest
from dataclasses import replace
import numpy as np
from work import n11_current_suspension as design


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.c,cls.r=design.build(halfspan=.34)

    def test_original_body_and_equipment_preserved_with_owned_added_material(self):
        self.assertTrue(self.r['checks']['person_unmoved']);self.assertTrue(self.r['checks']['old_components_preserved'])
        self.assertAlmostEqual(self.r['added_mass_kg'],sum(x['mass_kg'] for x in self.r['frame_members'])+.5,places=10)
        self.assertEqual(len(self.c['straps']),8);self.assertFalse(self.r['full_mission_qualified'])
        self.assertFalse(self.r['hardware_qualified']);self.assertGreater(self.r['added_mass_kg'],9.)

    def test_actual_static_force_balance_without_body_guides(self):
        self.assertTrue(self.r['passed']);self.assertEqual(self.r['fixed_coordinates'],[7,8,9])
        self.assertLess(max(abs(self.r['free_body_acceleration'])),1e-7)
        self.assertLess(max(abs(self.r['person_wrench_residual'])),1e-7)
        self.assertGreater(min(b['tension_N'] for b in self.r['branches']),0.)
        self.assertLess(abs(self.r['brake_reaction_Nm']),145.)

    def test_old_offset_pickup_reintroduces_unbalanced_carrier(self):
        c=copy.deepcopy(self.c);c['outlet_assembly_m']=[-.17225173431926,.060963571767866,.237167777601529]
        m,e,s,_=design.a.build(c,backend='reference');n=m.mechanical.size
        M,_,G,free,target=design.a.h.system(m,s.drive,e,())
        C=np.column_stack((G[:,1],np.eye(n)[:,[7,8,9]]));R=np.linalg.solve(M,C)
        loads=np.linalg.solve(C.T@R,np.r_[target[1],np.zeros(3)]-C.T@free)
        acceleration=free+R@loads
        self.assertGreater(np.linalg.norm(acceleration[3:6]),1.)

    def test_direct_kkt_and_schur_agree_for_same_anchor_and_brake(self):
        m,e,s,_=design.a.build(self.c,backend='reference');n=m.mechanical.size
        M,_,G,free,target=design.a.h.system(m,s.drive,e,())
        C=np.column_stack((G[:,1],np.eye(n)[:,[7,8,9]]))
        direct=np.linalg.solve(np.block([[M,-C],[C.T,np.zeros((4,4))]]),np.r_[M@free,target[1],np.zeros(3)])
        ids=[*range(6),*range(n-8,n-2)]
        np.testing.assert_allclose(direct[:n][ids],self.r['free_body_acceleration'],atol=1e-8,rtol=0.)
        self.assertAlmostEqual(direct[n],self.r['brake_reaction_Nm'],places=8)

    def test_internal_straps_have_no_net_external_force_or_moment(self):
        a=design.a;m,e,s,_=a.build(self.c,backend='reference');n=m.mechanical.size;q=np.array(s.drive.q);v=np.zeros(n)
        F=sum((b.evaluate(m.mechanical,q,v)[0] for b in e.springs),start=np.zeros(n));fp=F[n-8:n-5]
        moment=np.cross(q[:3],F[:3])+np.linalg.solve(a.w.rotation(q[3:6])[1].T,F[3:6])+np.cross(q[n-8:n-5],fp)+np.linalg.solve(a.w.rotation(q[n-5:n-2])[1].T,F[n-5:n-2])
        np.testing.assert_allclose(F[:3]+fp,0.,atol=1e-9);np.testing.assert_allclose(moment,0.,atol=1e-8)

    def test_intersecting_narrower_geometry_remains_failed(self):
        _,r=design.build(halfspan=.32)
        self.assertFalse(r['passed']);self.assertTrue(r['clearance_hits'])

    def test_invalid_sections_rejected(self):
        for kw in (dict(halfspan=.1),dict(width=.002,wall=.002),dict(halfspan=float('nan')),dict(width=float('inf'))):
            with self.assertRaises(ValueError):design.build(**kw)


if __name__=='__main__':unittest.main()
