import copy,unittest
import numpy as np
from scripts import n04_model as a,n09_direct_package as package,n09_direct_exit_route as direct,n09_single_layer_route as route


class Tests(unittest.TestCase):
    def test_inventory_translation_and_rotors_owned_once(self):
        c=package.reference(8);m,e,s,r=a.build(c);mm=m.mechanical;q=np.array(s.drive.q)
        self.assertAlmostEqual(r['total_mass_kg'],172.7007842780065,places=6)
        moving=r['moving_mass_owner'];self.assertAlmostEqual(moving['mass_kg'],.842)
        P=np.array(r['carrier_principal_to_assembly']);axis=np.array(c['guide_rotor']['axis_assembly'])
        J=P@np.diag(mm.dry_inertia)@P.T+(sum(r['explicit_axial_moments'].values())+mm.traverse_rotor_inertia)*np.outer([0,1,0],[0,1,0])+mm.guide_axial_inertia*np.outer(axis,axis)
        np.testing.assert_allclose(J,r['carrier_rigid_tensor_before_axial_split'],atol=1e-12)
        shift=np.array([.3,-.2,.1]);v=np.zeros(mm.size);v[:3]=shift;v[mm.size-8:mm.size-5]=shift
        for i in range(mm.cells):v[7+3*i:10+3*i]=shift
        self.assertAlmostEqual(2*a.w.kinetic(mm,q,v),r['total_mass_kg']*(shift@shift),places=9)

    def test_phase_geometry_and_mesh_envelope(self):
        for cells in (8,16,32,48):
            c=package.reference(cells);m,e,s,r=a.build(c);mm=m.mechanical
            self.assertEqual(mm.cells,cells+8);self.assertLessEqual(mm.cells,64)
            for free in (.6,8.,16.):
                g=direct.geometry(route.Route(),free);q=np.array(s.drive.q);q[6]=free+g['internal_m'];a.w.validate(mm,q)
                center=np.array(next(x['center_m'] for x in c['package']['components'] if x['name']=='left_drum'))
                P,_=a.w.rotation(q[3:6]);p=q[:3]+P@a.w.outlet_local(mm,q[6])
                np.testing.assert_allclose(p,center+g['pickup'],atol=2e-14)
                G=q[:3]+P@(np.array(e.guide.center)+np.array(mm.carriage_slope)*(q[6]-mm.carriage_reference_length))
                np.testing.assert_allclose(G,center+g['guide_center'],atol=2e-14)
                knots=a.w.reference_knots(mm,q[6]);self.assertTrue(np.all(np.diff(knots)>0));self.assertAlmostEqual(knots[-1],q[6])

    def test_malformed_ownership_phase_and_geometry_rejected(self):
        original=package.reference(8)
        for defect in ('duplicate','phantom','same_owner','pitch_ratio','excess_rotor','bad_radial','outlet'):
            c=copy.deepcopy(original)
            if defect=='duplicate':c['traverse']['moving_components'].append(c['traverse']['moving_components'][0])
            elif defect=='phantom':c['traverse']['moving_components'].append('unlisted_mass')
            elif defect=='same_owner':c['traverse']['rotating_component']='left_carriage'
            elif defect=='pitch_ratio':c['traverse']['drum_teeth']=21
            elif defect=='excess_rotor':c['traverse']['rotating_inertia_kg_m2']=1.
            elif defect=='bad_radial':c['single_layer']['radial_direction_assembly']=[0.,1.,0.]
            else:c['outlet_assembly_m'][0]+=.001
            with self.assertRaises(ValueError,msg=defect):a.build(c)


if __name__=='__main__':unittest.main()
