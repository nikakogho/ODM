"""Keep the unloaded entry separate from a direct, tensioned static pose."""
from itertools import product
from math import cos, hypot, sin
import unittest

from scripts import nine_pack as pack, nine_preload as study


class NinePreload(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = pack.b.read(study.OUTPUT)
        cls.old = {}
        for path, kg in ((pack.load.OUTPUT, 2.5), (pack.OUTPUT, pack.pack_mass())):
            for row in pack.b.read(path)['rows']:
                if (row['kg'], row['shape']) == (60, 'short'):
                    cls.old[row['pairKg'], kg] = row

    def test_entry(self):
        self.assertEqual(self.data['sources'], study.sources())
        for field in ('transition', 'loadedMotion', 'physicalFit'):
            self.assertIsNone(self.data[field])
        rows = self.data['rows']
        self.assertCountEqual([(r['pairKg'], r['packKg']) for r in rows],
                              product((7., 8.46, 8.56), (2.5, pack.pack_mass())))
        failed = []
        for r in rows:
            self.assertEqual((r['kg'], r['shape']), (60, 'short'))
            key = r['pairKg'], r['packKg']
            prior = self.old[key]
            self.assertAlmostEqual(r['gearKg'], prior['gearKg'])
            self.assertAlmostEqual(r['heelMm'], prior['heelMm'])
            if prior['stop'] == 'flat start':
                failed.append(key)
                self.assertEqual(r['entry'], 'no flat start')
                self.assertLess(r['heelMm'], 0)
            else:
                self.assertIsNone(prior['stop'])
                self.assertEqual(r['entry'], 'flat')
                self.assertGreater(r['heelMm'], 0)
            self.assertGreater(r['loadedHeelMm'], 0)
            self.assertLess(max(abs(r['linear']), abs(r['angular'])), 1e-6)
        self.assertCountEqual(failed, [(8.46, 2.5), (8.56, 2.5)])

    def test_moment_about_heel(self):
        cfg, m, _, _ = pack.load.study.transfer(60, 'short')
        def rotate(v):
            y, z = v
            return cos(m.flat)*y - sin(m.flat)*z, sin(m.flat)*y + cos(m.flat)*z

        # Reconstruct the flat pose from the heel at floor level and the first
        # wall point touching. No balance solve or pressure estimate is used.
        jy, jz = rotate(m.lower)
        heel_y, heel_z = jy + m.sole[0][0], jz + m.sole[0][1]
        origin_z = m.wall - max(rotate(v)[1] for v in m.tips)
        ends = pack.load.p.pitch.floor.frame.g.a.base.trial.reference(60)['ends']
        tension = cfg['drive']['tail_tension_n']
        self.assertEqual(tension, 40.)
        vertical = horizontal = moment = 0.
        for side, end in zip(('left', 'right'), ends, strict=True):
            ex, *eye = cfg['geometry'][side + '_eye_lower_local_m']
            ey, ez = rotate(eye)
            dx, dy, dz = end[0] - ex, end[1] - (ey - heel_y), end[2] - (ez + origin_z)
            scale = tension / hypot(dx, dy, dz)
            vertical += scale*dy
            horizontal += scale*dz
            moment += scale*((ey - heel_y)*dz - (ez - heel_z)*dy)
        for r in self.data['rows']:
            weight = (r['kg'] + r['gearKg'])*m.gravity
            self.assertAlmostEqual(r['pullN'], tension)
            self.assertAlmostEqual(r['wallN'], 0.)
            self.assertAlmostEqual(r['groundN'] + vertical, weight)
            self.assertAlmostEqual(r['horizontalN'] + horizontal, 0.)
            self.assertLess(abs(r['horizontalN']), .3*r['groundN'])
            # Weight acts through the signed unloaded margin even if the
            # centre is behind the heel. Both floor forces act at floor height.
            expected = (weight*r['heelMm'] + 1000*moment)/r['groundN']
            self.assertAlmostEqual(r['loadedHeelMm'], expected)
            self.assertLess(expected, 1000*(m.sole[1][1] - m.sole[0][1]))
