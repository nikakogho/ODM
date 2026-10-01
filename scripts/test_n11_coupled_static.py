import copy,json,unittest
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from work import n11_coupled_static as coupled,n11_coupled_clearance as clear,n11_coupled_campaign as campaign


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder=Path('work/n11-light-sections-v1/40x3');cls.c=json.loads((folder/'input.json').read_bytes());cls.d=json.loads((folder/'design.json').read_bytes());cls.detail=json.loads(coupled.route.DETAIL.read_bytes())
        cls.m=coupled.Model(cls.c,cls.d,cls.detail);cls.r=cls.m.solve()

    def test_coupled_balance_at_unchanged_rest_lengths(self):
        self.assertTrue(self.r['passed']);self.assertLess(np.linalg.norm(self.r['state']['person_force']),1e-6)
        self.assertLess(np.linalg.norm(self.r['state']['whole_moment']),1e-6)
        self.assertGreater(self.r['maximum_node_displacement_m'],.015)
        self.assertGreater(np.linalg.norm(self.r['person_translation_m']),.015)
        np.testing.assert_array_equal(self.m.rest,[s['rest_m'] for s in self.c['straps']])

    def test_equilibrium_is_seed_independent_locally(self):
        seed=self.r['unknowns'].copy();seed[self.m.n:self.m.n+3]+=[.002,-.001,.003]
        other=self.m.solve(seed);self.assertTrue(other['passed'])
        np.testing.assert_allclose(other['unknowns'],self.r['unknowns'],atol=1e-7,rtol=0.)

    def test_mass_and_interpolation_ownership(self):
        m=self.m
        mass=sum(p['mass_kg'] for p in self.c['package']['components'] if p['name'].startswith(('light_','mount_light_')))
        self.assertAlmostEqual(sum(x[0] for x in m.samples),mass,places=10)
        np.testing.assert_allclose(m.state(np.zeros(m.n+8))['com'],m.original_com,atol=1e-12)
        for member in m.members:
            for s,node in [(0,0),(1,1)]:
                B=coupled.shape_matrix(s*member['length'],member['length'],member['T']);expected=np.zeros((3,12));expected[:,6*node:6*node+3]=np.eye(3)
                np.testing.assert_allclose(B,expected,atol=1e-12)

    def test_consistent_gravity_matches_potential_derivative(self):
        m=self.m;x=self.r['unknowns'];state=m.state(x);u=state['u'];g=state['g'];force=sum(mass*B.T@g for mass,p,B in m.samples)
        rng=np.random.default_rng(22);du=rng.normal(size=len(u));h=1e-6
        def potential(u):return -sum(mass*g@(p+B@u) for mass,p,B in m.samples)
        self.assertAlmostEqual((potential(u+h*du)-potential(u-h*du))/(2*h),-force@du,places=7)

    def test_tangent_stiffness_and_energy_are_positive(self):
        self.assertGreater(min(np.linalg.eigvalsh(self.m.Kactive)),0.)
        self.assertLess(max(abs(self.m.Kactive-self.m.Kactive.T).flat),1e-8)

    def test_outward_surface_strap_is_not_a_roundoff_penetration(self):
        R=Rotation.from_rotvec([.003,-.002,.001]).as_matrix();center=np.array([.08,-.45,-.38]);half=np.array([.2,.85,.125])
        anchor=center+R@np.array([.2,.1,.08]);eye=center+R@np.array([.5,.4,.2]);h=clear.body_hit(anchor,eye,center,R,half)
        self.assertTrue(h is None or not h['interior'])
        inside=anchor-R@np.array([1e-9,0,0]);self.assertTrue(clear.body_hit(inside,eye,center,R,half)['interior'])
        inward=center+R@np.array([0.,0.,0.]);self.assertTrue(clear.body_hit(anchor,inward,center,R,half)['interior'])

    def test_deformed_clearance_uses_actual_body_pose(self):
        r=clear.inspect(self.m,self.r['state']);self.assertTrue(r['passed']);self.assertEqual(r['hits'],[])
        moved=copy.deepcopy(self.r['state']);moved['translation']+=np.array([0.,0.,.3])
        self.assertFalse(clear.inspect(self.m,moved)['passed'])

    def test_invalid_interface_stiffness_rejected(self):
        for a,b in [(1.,None),(-1.,1.),(float('nan'),1.)]:
            with self.assertRaises(ValueError):coupled.Model(self.c,self.d,self.detail,a,b)

    def test_brace_mass_is_owned_without_new_world_supports(self):
        c,d=campaign.braced(self.c,self.d,'planar');m=coupled.Model(c,d,self.detail)
        self.assertEqual(len(m.roots),4);self.assertEqual(len(m.members),12)
        self.assertGreater(m.payload_mass,self.m.payload_mass)
        self.assertEqual(c['straps'],self.c['straps'])


if __name__=='__main__':unittest.main()
