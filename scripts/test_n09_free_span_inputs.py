import unittest
import numpy as np
from scripts import n09_direct_package as package,n09_mesh_contract as mesh,n04_model as a


class Tests(unittest.TestCase):
    def test_independent_mesh_preserves_geometry_inventory_and_contact_window(self):
        inputs=[package.reference(16,free_cells=n) for n in (4,8,16,32)]
        for c in inputs:
            part=mesh.Partition(**{k:tuple(v) if isinstance(v,list) else v for k,v in c['cable']['partition'].items()})
            self.assertEqual(part.cells,c['cable']['cells'])
            np.testing.assert_allclose(part.knots(c['cable']['initial_length_m'])[:21],np.r_[np.linspace(0,.1,5),np.linspace(.1,.18,17)[1:]],atol=1e-15)
            m,_,_,r=a.build(c)
            self.assertAlmostEqual(r['total_mass_kg'],172.70078444811393,places=5)
            self.assertEqual(m.mechanical.total_length,20.)
            for key in ('package','single_layer','traverse','rolling_guide','straps','person'):self.assertEqual(c[key],inputs[0][key])

    def test_stiffness_changes_only_declared_material_input(self):
        a=package.reference();b=package.reference(ea_N=810000.)
        self.assertEqual(b['cable']['ea_N'],810000.)
        b['cable']['ea_N']=a['cable']['ea_N'];self.assertEqual(a,b)

    def test_invalid_inputs_rejected(self):
        for free in (0,-1,True,2.5,41):
            with self.assertRaises(ValueError):package.reference(free_cells=free)
        with self.assertRaises(ValueError):package.reference(48,free_cells=16)
        for ea in (0,-1,True,float('nan'),float('inf')):
            with self.assertRaises(ValueError):package.reference(ea_N=ea)


if __name__=='__main__':unittest.main()
