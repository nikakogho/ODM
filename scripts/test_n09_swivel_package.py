import copy,unittest
import numpy as np
from scripts import n09_swivel_package as p,n04_model as a,mass_properties as mp,n11_tube_inventory as tubes


class SwivelPackage(unittest.TestCase):
    def test_annulus_independent_ring_and_solid_bounds(self):
        I=mp.annulus_y_inertia(2.,[.05,.10,.05],.01)
        self.assertAlmostEqual(I[1,1],2*(.025**2+.005**2)/2)
        self.assertAlmostEqual(I[0,0],2*(3*(.025**2+.005**2)+.1**2)/12)
        with self.assertRaises(ValueError):mp.annulus_y_inertia(2.,[.05,.1,.05],.06)

    def test_inventory_mass_and_bearing_split_owned_once(self):
        c,inventory=p.reference();m,e,s,r=a.build(c);base=a.build(p.original.reference())[3]
        self.assertAlmostEqual(r['total_mass_kg']-base['total_mass_kg'],inventory['added_material_mass_kg']-inventory['removed_mass_kg'])
        rows={x['name']:x for x in c['package']['components']}
        for side in ('left','right'):
            for which in ('near','far'):
                self.assertAlmostEqual(sum(rows[f'{side}_pivot_{which}_{race}']['mass_kg'] for race in ('inner','outer')),.09)
            self.assertAlmostEqual(sum(rows[f'{side}_pivot_thrust_{race}']['mass_kg'] for race in ('fixed','moving')),.056)
            self.assertNotIn(side+'_guide_mount',rows)
        self.assertAlmostEqual(m.mechanical.swivel_mass,sum(rows[n]['mass_kg'] for n in c['swivel']['components']))
        self.assertLess(m.mechanical.swivel_mass,m.mechanical.carriage_mass)
        self.assertFalse(inventory['complete_inventory'])

    def test_inventory_reconstructs_true_annular_tensor(self):
        c,_=p.reference();row=next(r for r in c['package']['components'] if r['name']=='left_pivot_shaft')
        expected=mp.annulus_y_inertia(row['mass_kg'],row['dimensions_m'],row['bore_diameter_m'])
        np.testing.assert_allclose(a.component(row,c['package']).inertia_kg_m2,expected,atol=1e-14)
        self.assertFalse(np.allclose(expected,mp.box_inertia(row['mass_kg'],row['dimensions_m']),rtol=1e-6,atol=1e-12))

    def test_phased_yaw_package_uniform_translation_and_initial_positive_mass(self):
        c,_=p.reference(contact_cells=8,free_cells=4);m,e,s,r=a.build(c);mm=m.mechanical;q=np.array(s.drive.q);v=np.zeros(mm.size)
        shift=np.array([.1,-.2,.3]);v[:3]=shift;v[mm.size-8:mm.size-5]=shift
        for i in range(mm.cells):v[7+3*i:10+3*i]=shift
        for angle in (-.7,0.,.7):
            q[mm.swivel_index]=angle;M=a.w.mass(mm,q)
            self.assertGreater(min(np.linalg.eigvalsh(M)),0.)
            self.assertAlmostEqual(2*a.w.kinetic(mm,q,v),r['total_mass_kg']*(shift@shift),places=10)

    def test_square_tube_cross_axis_is_not_arbitrarily_twisted(self):
        member=dict(name='test',start_m=[0,0,0],end_m=[1,0,0],outer_width_m=.04,wall_m=.003,mass_kg=2700*(.04**2-.034**2),cross_axis_m=[0,0,1])
        template=p.original.reference()['package']['components'][0];rows=tubes.parts(member,template)
        np.testing.assert_allclose(np.asarray(rows[0]['rotation'])[:,1],[0,0,1])
        bad=copy.deepcopy(member);bad['cross_axis_m']=[1,0,0]
        with self.assertRaises(ValueError):tubes.parts(bad,template)

    def test_cylinder_support_plane_preserves_real_overlap(self):
        from work.n09_swivel_assembly_clearance import cylinder_box_separates
        cylinder=dict(shape='uniform_annulus_y',rotation=np.eye(3).tolist(),center_m=[0,0,0],dimensions_m=[.042,.017,.042])
        box=dict(shape='uniform_box_proxy',rotation=np.eye(3).tolist(),center_m=[0,0,-.03],dimensions_m=[.06,.01,.006])
        self.assertTrue(cylinder_box_separates(cylinder,box))
        box['center_m']=[0,0,-.02]
        self.assertFalse(cylinder_box_separates(cylinder,box))
        self.assertFalse(cylinder_box_separates(box,cylinder))


if __name__=='__main__':unittest.main()
