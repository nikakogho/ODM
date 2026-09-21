import unittest
from dataclasses import replace
import numpy as np
from scripts import receiver_replay_geometry as geometry,supported_carrier_person as fixture,compliant_receiver_person as receiver


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        m,y,_,_=fixture.initial(2);m=replace(m,drive=replace(m.drive,mechanical=replace(m.drive.mechanical,fixed_hook=None)))
        cls.model=receiver.Model(m,tuple(map(float,y[18:21])));cls.y=np.r_[y,0.]
    def test_actual_terminal_and_attachment_points(self):
        m=self.model;y=self.y;r=geometry.frame(m,y,0.,'reference')
        np.testing.assert_allclose(r['cable'][-1],y[18:21],atol=1e-12,rtol=0.)
        self.assertEqual(sum(s['mass_kg'] for s in r['segments']),120.)
        np.testing.assert_allclose(r['straps'][0]['equipment'],m.base.straps[0].chassis_point)
        np.testing.assert_allclose(r['straps'][0]['person'],y[m.base.drive_size:m.base.drive_size+3]+m.base.straps[0].body_point)
    def test_translation_changes_positions_not_sizes(self):
        m=self.model;y=self.y.copy();delta=np.array([1.,2.,3.]);before=geometry.frame(m,y,0.,'reference')
        y[:3]+=delta;y[18:21]+=delta;y[m.base.drive_size:m.base.drive_size+3]+=delta
        after=geometry.frame(replace(m,anchor=tuple(map(float,np.array(m.anchor)+delta))),y,0.,'reference')
        for key in ('equipment','outlet','terminal','receiver_anchor','drum_center'):np.testing.assert_allclose(np.array(after[key])-before[key],delta,atol=1e-12)
        np.testing.assert_allclose(np.array(after['cable'])-before['cable'],np.tile(delta,(3,1)),atol=1e-12)
        self.assertEqual(after['drum_radius_m'],before['drum_radius_m'])
    def test_nonfinite_and_open_cable_rejected(self):
        for key in ('nan','closure'):
            y=self.y.copy();y[0]=float('nan') if key=='nan' else .1
            with self.assertRaises(ValueError):geometry.frame(self.model,y,0.,'bad')


if __name__=='__main__':unittest.main()
