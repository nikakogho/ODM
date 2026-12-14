"""Compare upper cargo exclusions against independently balanced, centred controls."""
from hashlib import sha256
from itertools import product
from pathlib import Path
import unittest
from unittest.mock import patch

from scripts import cargo_pitch as cargo


class CargoPitch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = cargo.limits()
        cls.refs = cargo.references()

    def test_archives_and_mass_split(self):
        sources = cargo.hashes()
        self.assertIn('scripts/cargo_pitch.py', sources)
        for key, digest in sources.items():
            self.assertFalse(Path(key).is_absolute())
            self.assertEqual(sha256((cargo.ROOT / key).read_bytes()).hexdigest(), digest)
        for ref, old in zip(self.refs, cargo.matched_controls(), strict=True):
            self.assertTrue(ref['reproduced'])
            self.assertEqual(ref['initialization'], old['initialization'])
            self.assertEqual(ref['settingHash'], old['settingHash'])
            self.assertEqual(ref['configuration'], cargo.model.b.digest(cargo.configuration(ref['kg'])))
            self.assertAlmostEqual(ref['upperKg'], .45 * ref['kg'] + 24)
            self.assertAlmostEqual(ref['lowerKg'], .55 * ref['kg'] + 16)
            self.assertNotEqual(ref['configuration'], cargo.model.b.digest(cargo.model.configuration(ref['kg'])))

    def test_offsets_need_wider_window(self):
        shifts = [abs(r['setting']['translation_m']) for r in self.refs]
        self.assertEqual(cargo.pitch.bounds.PLAN['midpointRadiusM'], .016)
        self.assertEqual([v > .016 for v in shifts], [True, True, False])
        self.assertLess(max(shifts), cargo.RADIUS_M)
        self.assertEqual(cargo.RADIUS_M, .020)
        self.assertEqual(cargo.BOX, dict(kg=24, y=[-150, 420], z=[-420, 350]))

    def test_necessary_bound_keeps_centred_controls(self):
        index = {(r['kg'], r['profile'], r['origin']): r['minDepthMm'] for r in self.rows}
        self.assertEqual(len(self.rows), 18)
        self.assertEqual(set(index), set(product((60, 80, 120), ('short', 'hip-broad', 'chest-broad'),
                                                 ('waist', 'hip'))))
        profiles = {p['id']: p for p in cargo.model.profiles()}
        with patch.object(cargo.model, 'configuration', cargo.configuration):
            for ref in self.refs:
                # Putting the upper mass at the original centre reproduces the
                # prepared start, so the relaxation must allow this coordinate.
                f = cargo.pb.frame(ref)
                self.assertGreater(cargo.pb.control(ref)['result']['share'], .1)
                kg = ref['kg']
                for name in cargo.PROFILES:
                    p = profiles[name]
                    self.assertEqual(index[kg, name, 'waist'], index[kg, 'short', 'waist'])
                    for origin in ('hip', 'waist'):
                        coord = [1000 * f.original[i] + p['waist'][i] - p[origin][i] for i in (1, 2)]
                        for k, value in zip(('y', 'z'), coord, strict=True):
                            self.assertLessEqual(cargo.BOX[k][0], value)
                            self.assertLessEqual(value, cargo.BOX[k][1])
                        self.assertLessEqual(index[kg, name, origin], coord[1])
                        self.assertGreater(index[kg, name, origin], cargo.BOX['z'][0])


if __name__ == '__main__':
    unittest.main()
