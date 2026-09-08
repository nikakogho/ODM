from dataclasses import replace
import unittest
import xml.etree.ElementTree as ET
from simulation.src.odm_sim import r13_fixed_material_engine as m


class FixedMaterialSchemaTests(unittest.TestCase):
    def fixture(self): return m.Cable(((0.,0.,0.),(.1,0.,0.),(.3,0.,0.)),(.1,.2),(0.,0.,.1))

    def test_lumped_mass_is_owned_once_for_nonuniform_mesh(self):
        c=self.fixture(); self.assertAlmostEqual(sum(c.masses),.1+.3*.015)
        self.assertAlmostEqual(c.masses[1],.15*.015)
        root=ET.fromstring(m.xml(c,1e-7,contact=True))
        self.assertAlmostEqual(sum(float(n.attrib['mass']) for n in root.findall('.//inertial')),sum(c.masses))
        self.assertEqual(root.find('.//flex/edge').attrib,{'stiffness':'0','damping':'0'})

    def test_tension_only_constants_and_pinned_mass_are_explicit(self):
        c=replace(self.fixture(),pinned=(0,)); root=ET.fromstring(m.xml(c,1e-7))
        self.assertEqual(len(root.findall('.//body')),2)
        self.assertEqual(len(root.findall('.//joint')),6)
        for length,edge in zip(c.reference_lengths,root.findall('./tendon/spatial')):
            self.assertAlmostEqual(float(edge.attrib['stiffness']),c.ea/length)
            self.assertEqual(tuple(map(float,edge.attrib['springlength'].split())),(0.,length))
        self.assertAlmostEqual(sum(float(n.attrib['mass']) for n in root.findall('.//inertial')),sum(c.masses)-c.masses[0])

    def test_schema_rejects_invalid_inputs_and_is_deterministic(self):
        c=self.fixture(); self.assertEqual(m.xml(c,1e-7),m.xml(c,1e-7))
        for changes in ({'ea':0.},{'density':-1.},{'radius':float('nan')},{'pinned':(0,0)},{'pinned':(True,)},
                        {'reference_lengths':(.1,)},{'payload_masses':(0.,0.,-1.)},{'points':((0.,0.,0.),)*3}):
            with self.assertRaises(m.EnergyError): replace(c,**changes)
        with self.assertRaises(m.EnergyError): m.xml(c,0.)
        with self.assertRaises(m.EnergyError): m.xml(c,1e-7,gravity=(0.,0.))
        with self.assertRaises(m.EnergyError): m.xml(c,1e-7,contact=1)


if __name__=='__main__': unittest.main()
