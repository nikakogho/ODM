"""Independent controls for the lightweight tilted-suspension diagnostic."""
import copy,json,unittest
import numpy as np
from scipy.optimize import linprog
from work import n11_light_suspension as design,n11_light_route_screen as route


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c,cls.r=design.build(.5,(.08,0.,-.1),verify=True,eye_y=-.15,crossed=True,stagger=.1)

    def test_exact_owned_mass_and_explicit_shift(self):
        old=json.loads(design.heavy.SOURCE.read_bytes())['input'];new={p['name']:p for p in self.c['package']['components']}
        for p in old['package']['components']:
            expected=copy.deepcopy(p)
            if p['owner']=='person_harness':expected['center_m']=(np.array(p['center_m'])+[.08,0.,-.1]).tolist()
            self.assertEqual(new[p['name']],expected)
        self.assertEqual(len(self.r['frame_members']),8)
        self.assertAlmostEqual(self.r['added_mass_kg'],sum(p['mass_kg'] for p in self.r['frame_members'])+.1,places=11)
        self.assertLess(self.r['added_mass_kg'],2.)

    def test_independent_nonnegative_lp_agrees(self):
        def check(r,c):
            points=[(c['person']['mass_kg'],np.array(c['person']['center_assembly_m']))]+[(p['mass_kg'],np.array(p['center_m'])) for p in c['package']['components'] if p['owner']=='person_harness']
            mass=sum(m for m,p in points);center=sum(m*p for m,p in points)/mass;columns=[]
            for b in r['branches']:
                u=(b['eye']-b['anchor'])/b['length_m'];columns.append(np.r_[u,np.cross(b['anchor']-center,u)])
            return linprog(np.ones(8),A_eq=np.array(columns).T,b_eq=np.r_[-mass*np.array(c['gravity_m_s2']),np.zeros(3)],bounds=(0,None),method='highs').success
        self.assertTrue(check(self.r,self.c))
        c,r=design.build(.5,(0.,0.,-.1),eye_y=-.15)
        self.assertFalse(check(r,c));self.assertFalse(r['checks']['wrench_solution'])

    def test_unstaggered_crossing_not_promoted(self):
        _,r=design.build(.5,(.08,0.,-.1),eye_y=-.15,crossed=True,stagger=0.)
        self.assertFalse(r['passed']);self.assertFalse(r['checks']['path_clearance'])

    def test_reduced_direct_kkt_has_no_body_restraints(self):
        a=design.a;m,e,s,_=a.build(self.c,backend='reference');n=m.mechanical.size
        M,_,G,free,target=a.h.system(m,s.drive,e,());C=np.column_stack((G[:,1],np.eye(n)[:,[7,8,9]]))
        answer=np.linalg.solve(np.block([[M,-C],[C.T,np.zeros((4,4))]]),np.r_[M@free,target[1],np.zeros(3)])
        np.testing.assert_allclose(answer[:n][[*range(6),*range(n-8,n-2)]],0.,atol=1e-8)
        self.assertAlmostEqual(answer[n],self.r['brake_reaction_Nm'],places=8)
        self.assertTrue(self.r['passed']);self.assertFalse(self.r['actual_guide_contact_qualified'])

    def test_tilt_is_coordinate_covariant(self):
        _,com=design.heavy.payload(self.c);arm=np.array(self.c['outlet_assembly_m'])-com;g=np.array(self.c['gravity_m_s2'])
        self.assertLess(np.linalg.norm(np.cross(arm,g)),1e-10)
        self.assertAlmostEqual(np.linalg.norm(g),9.81,places=12)
        self.assertGreater(self.r['tilt_from_upright_deg'],60.)

    def test_finite_guide_rejects_equivalent_equilibrium(self):
        detail=json.loads(route.DETAIL.read_bytes());r=route.reconstruct(self.c,self.c['cable']['direction'],detail)
        self.assertLess(r['arc_endpoint_error_m'],1e-10);self.assertLess(abs(r['tangent_orthogonality']),1e-10)
        self.assertTrue(r['short_forward_wrap']);self.assertGreater(r['external_moment_norm_Nm'],50.)
        self.assertEqual(r['clearance_hits'],[]);self.assertEqual(r['housing_hits'],[])
        self.assertFalse(r['physical_guide_contact_qualified'])

    def test_invalid_geometry_rejected(self):
        for kw in (dict(stagger=float('nan')),dict(stagger=.5),dict(crossed=1),dict(shift=(0.,0.,1.)),dict(halfspan=float('nan')),dict(eye_y=-.5)):
            with self.subTest(kw=kw),self.assertRaises(ValueError):design.build(**kw)
        with self.assertRaises(ValueError):route.reconstruct(self.c,[0.,2.,0.],json.loads(route.DETAIL.read_bytes()))


if __name__=='__main__':unittest.main()
