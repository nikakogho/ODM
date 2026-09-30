import unittest
import numpy as np
from scripts import n09_direct_exit_route as direct,n09_single_layer_route as route,n09_direct_package as package,n04_model as a
from work import n09_rebuilt_swivel_geometry as rebuilt


class ExtendedRoute(unittest.TestCase):
    def test_inventory_and_tangent_closure_across_travel(self):
        r=route.Route()
        for L in (.6,1.,8.,16.):
            old=direct.geometry(r,L)
            for shift in (.04,.12,.14):
                g=direct.geometry(r,L,outward_shift=shift)
                self.assertAlmostEqual(g['wound_m']+g['internal_m']+L,r.total_rope,places=13)
                self.assertAlmostEqual(old['wound_m']-g['wound_m'],shift,places=13)
                self.assertAlmostEqual(g['internal_m']-old['internal_m'],shift,places=13)
                direction=np.asarray(g['guide_entry'])-g['pickup'];direction/=np.linalg.norm(direction)
                np.testing.assert_allclose(direction,g['incoming_direction'],atol=1e-13)
                np.testing.assert_allclose(np.asarray(g['hook_position'])-g['guide_exit'],[0,L,0],atol=1e-13)
                self.assertAlmostEqual(np.linalg.norm(np.asarray(g['guide_entry'])-g['guide_center']),g['bend_radius_m'],places=13)

    def test_takeoff_phase_changes_but_guide_height_cancels(self):
        r=route.Route();old=direct.geometry(r,8.);new=direct.geometry(r,8.,outward_shift=.12)
        expected=-r.k/r.helix_radius*.12
        self.assertAlmostEqual(new['pickup'][1]-old['pickup'][1],expected,places=13)
        self.assertAlmostEqual(new['guide_center'][1],old['guide_center'][1],places=13)
        self.assertAlmostEqual(new['drive_torque_Nm'],old['drive_torque_Nm'],places=13)

    def test_extended_partition_and_actual_takeoff_rebuild(self):
        old=package.reference(16,8.,free_cells=8);c=package.reference(16,8.,free_cells=8,outward_shift=.12,side_shift=.05)
        m,e,s,report=a.build(c);mm=m.mechanical
        self.assertAlmostEqual(c['cable']['initial_length_m']-old['cable']['initial_length_m'],.12,places=13)
        np.testing.assert_allclose(np.diff(a.w.reference_knots(mm,s.drive.q[6]))[4:20],.005,atol=1e-14)
        p=a.w.kinematics(mm,np.asarray(s.drive.q))[3][0]
        np.testing.assert_allclose(p,c['outlet_assembly_m'],atol=1e-13)
        self.assertAlmostEqual(mm.total_length-s.drive.q[6],direct.geometry(route.Route(),8.,outward_shift=.12)['wound_m'])
        # Relocation does not invent or remove mass. Bearing/yoke owners are a separate join.
        self.assertAlmostEqual(report['total_mass_kg'],a.build(old)[3]['total_mass_kg'])

    def test_negative_or_exhausted_inventory_extension_rejected(self):
        for shift in (-.1,float('nan'),100.):
            with self.assertRaises(ValueError):direct.geometry(route.Route(),8.,outward_shift=shift)

    def test_projecting_shaft_requires_a_setback(self):
        c=package.reference(16,8.,free_cells=8,outward_shift=.12,side_shift=.05)
        row=next(r for r in c['package']['components'] if r['name']=='left_guide_block')
        box=dict(center=row['center_m'],rotation=row['rotation'],half=np.asarray(row['dimensions_m'])/2)
        self.assertTrue(rebuilt.pivot.swivel.overlap(box,rebuilt.new_boxes(c,shaft_front=0.)['shaft']))
        self.assertFalse(rebuilt.pivot.swivel.overlap(box,rebuilt.new_boxes(c)['shaft']))
        self.assertEqual(rebuilt.inspect(c,[-60,0,60]),dict(fixed_hits=[],steering_hits=[]))


if __name__=='__main__':unittest.main()
