import json,tempfile,unittest
from pathlib import Path
import numpy as np
from work import n09_swivel_loaded_initial as initial,n09_swivel_loaded_probe as probe


class LoadedInitial(unittest.TestCase):
    def test_fresh_seed_has_no_hidden_yaw_or_vertical_support(self):
        c,m,e,s,fixed,report=initial.seed(contact_cells=8,free_cells=4)
        mm=m.mechanical
        self.assertNotIn(mm.swivel_index,fixed)
        self.assertNotIn(1,fixed)
        self.assertNotIn(mm.size-7,fixed)
        self.assertFalse(set(range(7,7+3*mm.cells))&set(fixed))
        self.assertEqual(s.modes,(2,0));self.assertEqual(s.drive.mode,'brake')
        self.assertTrue(s.drive.isolated);self.assertFalse(any(s.drive.v))
        self.assertEqual(len(e.base.springs),len(c['straps'])+1)
        self.assertEqual(e.base.springs[-1].a.body,'world')
        self.assertEqual(e.base.springs[-1].b.body,'hook')

    def test_seed_world_translation_preserves_guide_and_receiver_geometry(self):
        c,m,e,s,fixed,report=initial.seed(contact_cells=8,free_cells=4)
        mm=m.mechanical;q=np.array(s.drive.q);R=initial.a.w.rotation(q[3:6])[0]
        np.testing.assert_allclose(q[:3]+R@np.array(e.guide.center),0.,atol=1e-14)
        hook=q[7+3*(mm.cells-1):10+3*(mm.cells-1)]
        offset=np.array(e.base.springs[-1].a.position)-hook
        np.testing.assert_allclose(offset,[0,report['total_mass_kg']*9.81/100000,0],atol=1e-14)
        self.assertGreater(report['total_mass_kg'],175.)

    def test_failed_or_stale_receipt_cannot_be_loaded(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'receipt.json'
            for value in (dict(completed=False),dict(completed=True,sources_unchanged=False),dict(completed=True,sources_unchanged=True,sources={})):
                path.write_text(json.dumps(value),encoding='utf-8')
                with self.assertRaisesRegex(ValueError,'source-bound'):probe.load(path)


if __name__=='__main__':unittest.main()
