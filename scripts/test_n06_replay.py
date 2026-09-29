import unittest
import numpy as np
from scripts import n06_launch as f,n06_replay as replay


class Tests(unittest.TestCase):
    def fixture(self):
        c=f.reference();m,e,s,fixed,info=f.initial(c)
        row=dict(time=0.,q=list(s.drive.q),v=list(s.drive.v),phase='loaded',energy_error_J=0.,loads={})
        return c,m,row

    def test_geometry_and_mass_owner_count(self):
        c,m,row=self.fixture();data=replay.scene(c,[row]);self.assertEqual(len(data['boxes']),27)
        self.assertAlmostEqual(data['equipment_kg'],45.85401240400544)
        np.testing.assert_allclose(data['frames'][0]['cable'][-1],[-.32,-.15,.04],atol=1e-12)

    def test_slack_is_excess_material_not_invented_curve(self):
        c,m,row=self.fixture();row['q'][6]=10.7;row['q'][8]=8.1
        data=replay.scene(c,[row]);frame=data['frames'][0]
        self.assertAlmostEqual(frame['excess_m'],10.7-8.46)
        self.assertEqual(len(frame['cable']),2)

    def test_duplicate_clock_rejected(self):
        c,m,row=self.fixture()
        with self.assertRaisesRegex(ValueError,'clock'):replay.scene(c,[row,row])

    def test_unsupported_receiver_orientation_not_misdrawn(self):
        c,m,row=self.fixture();c['receiver']['normal']=[1.,0.,0.]
        with self.assertRaisesRegex(ValueError,'vertical receiver'):replay.scene(c,[row])


if __name__=='__main__':unittest.main()
