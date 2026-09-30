import copy
import json
from pathlib import Path
import unittest
import numpy as np
from scripts import n11_tube_inventory as tube,n03_package as package,mass_properties as mp,artifact_json
from work import n11_owned_mount_package as owned
from work import n11_member_clearance as clearance


class Tests(unittest.TestCase):
    def test_four_walls_match_hollow_section_mass_and_inertia(self):
        L=.6;w=.02;t=.002;rho=2700.;mass=rho*L*(w*w-(w-2*t)**2)
        member=dict(name='tube',start_m=[0,0,0],end_m=[L,0,0],outer_width_m=w,wall_m=t,mass_kg=mass)
        rows=tube.parts(member,package.reference()['components'][0]);parts=[owned.a.component(r,package.reference()) for r in rows];joined=mp.combine(parts)
        Ixx=rho*L*(w**4-(w-2*t)**4)/6;Iyy=mass*L*L/12+Ixx/2
        self.assertAlmostEqual(joined.mass_kg,mass,places=12)
        np.testing.assert_allclose(joined.center_m,[L/2,0,0],atol=1e-14)
        np.testing.assert_allclose(joined.inertia_kg_m2,np.diag([Ixx,Iyy,Iyy]),atol=1e-14,rtol=1e-12)

    def test_actual_package_owns_material_once_without_refitting_person(self):
        # Recompute this cheap static fixture under the current sources. A
        # historical sealed receipt is not a mutable unit-test fixture.
        before=clearance.sources();saved=clearance.run(rail_halfspan=.27,rear_offset=.24,package_widen=.20)
        saved.update(sources=before,sources_unchanged=before==clearance.sources());saved=artifact_json.normalize(saved);snapshot=copy.deepcopy(saved)
        c,r=owned.build(saved)
        self.assertEqual(saved,snapshot);self.assertTrue(r['unchanged_person_input']);self.assertTrue(r['unchanged_strap_inputs'])
        self.assertAlmostEqual(r['equipment_mass_kg']-r['old_equipment_mass_kg'],r['member_material_mass_kg'],places=10)
        self.assertFalse(r['complete_inventory']);self.assertFalse(r['fresh_equilibrium_qualified']);self.assertFalse(r['dynamic_mount_qualified'])
        self.assertEqual(r['additional_wall_components'],4*len(saved['frame']['members']))
        tampered=copy.deepcopy(saved);tampered['sources'][next(iter(tampered['sources']))]='0'*64
        with self.assertRaisesRegex(ValueError,'source changed'):owned.build(tampered)

    def test_invalid_or_mismatched_member_rejected(self):
        member=dict(name='bad',start_m=[0,0,0],end_m=[1,0,0],outer_width_m=.02,wall_m=.011,mass_kg=1.)
        with self.assertRaises(ValueError):tube.parts(member,package.reference()['components'][0])
        member['wall_m']=.002
        with self.assertRaises(ValueError):tube.parts(member,package.reference()['components'][0])


if __name__=='__main__':unittest.main()
