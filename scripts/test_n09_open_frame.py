import unittest
import numpy as np
from scripts import n04_model as a,n09_open_frame as frame,mass_properties as mp
from work.n09_route_development.route_clearance import segment_box


class Tests(unittest.TestCase):
    def test_mass_aperture_and_tensor_are_derived(self):
        original=a.reference();c,r=frame.apply(original);bars=[x for x in c['package']['components'] if x['name'].startswith('frame_bar_')]
        self.assertEqual(len(bars),4);self.assertAlmostEqual(r['derived_mass_kg'],2.,places=12)
        self.assertTrue(any(x['name']=='frame_guards' for x in original['package']['components']))
        body=mp.combine(a.component(x,c['package']) for x in bars)
        np.testing.assert_allclose(body.center_m,[0.,.47,-.04],atol=1e-14)
        mp.inertia_tensor(body.inertia_kg_m2)
        self.assertGreater(min(r['aperture_m']),.3)
        # A centreline through the aperture does not intersect any solid bar.
        for row in bars:
            center=np.array(row['center_m']);half=np.array(row['dimensions_m'])/2+.0025
            self.assertFalse(segment_box(np.array([-.091,.40,.1])-center,np.array([-.091,.55,.1])-center,half))
        m,_,_,report=a.build(c);self.assertAlmostEqual(report['total_mass_kg'],a.build(original)[3]['total_mass_kg'],places=11)

    def test_scaling_and_invalid_mass_reject(self):
        c=a.reference();_,light=frame.apply(c)
        _,heavy_material=frame.apply(c,7800.)
        self.assertLess(heavy_material['bar_width_m'],light['bar_width_m'])
        with self.assertRaises(ValueError):frame.apply(c,1.)
        with self.assertRaises(ValueError):frame.apply(frame.apply(c)[0])


if __name__=='__main__':unittest.main()
