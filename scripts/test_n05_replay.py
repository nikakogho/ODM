import json,tempfile,unittest
from pathlib import Path
import numpy as np
from scripts import n05_replay as replay


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source=replay.a.restart.ROOT/'work/n05-nominal-v3'
        cls.tmp=tempfile.TemporaryDirectory();cls.output=Path(cls.tmp.name)/'replay'
        cls.data=replay.export(cls.source,cls.output)

    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()

    def test_mass_and_actor_ownership(self):
        # 2 x 11 per-side items + 6 shared = 28 inventory components;
        # remove the active rope/projectile boxes, then add the person box.
        boxes=self.data['boxes'];self.assertEqual(len(boxes),27)
        self.assertEqual(len({b['name'] for b in boxes}),len(boxes))
        self.assertNotIn('left_projectile',{b['name'] for b in boxes})
        self.assertIn('right_projectile',{b['name'] for b in boxes})
        self.assertAlmostEqual(sum(b['mass_kg'] for b in boxes)+1.1,165.85401240400544)

    def test_export_clock_and_values_are_original_not_interpolated(self):
        raw=json.loads((self.source/'frames.json').read_text());self.assertEqual(len(raw),len(self.data['frames']))
        for original,exported in zip(raw,self.data['frames']):
            self.assertEqual(exported['time'],original['time']);self.assertEqual(exported['travel_m'],original['person_travel_m'])
            self.assertEqual(exported['current_A'],original['circuit'][0])

    def test_world_outlet_retains_original_assembly_frame(self):
        config=json.loads((self.source/'config.json').read_text());m,e,initial,report=replay.a.build(config['input'])
        for frame in self.data['frames'][::50]:
            translation=np.asarray(frame['poses']['carrier']['center'])-initial.drive.q[:3]
            np.testing.assert_allclose(frame['cable'][0],np.asarray(config['input']['outlet_assembly_m'])+translation,atol=1e-12,rtol=0)

    def test_no_remote_assets_or_unresolved_data_slot(self):
        html=(self.output/'replay.html').read_text(encoding='utf-8')
        self.assertNotIn('__N05_DATA__',html);self.assertNotIn('fetch(',html)
        self.assertIn('ideal guide supports',html);self.assertIn('single cable cell',html)


if __name__=='__main__':unittest.main()
