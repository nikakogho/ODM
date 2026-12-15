"""Independent static-force projection for the translated and rolled hold."""
from cmath import rect
from math import hypot
import unittest

from scripts import nine_roll_hold as study


class RollHold(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.rows = cls.data['rows']
        cls.base = study.read('project/nine-lateral-split.json')
        cls.fixed = study.read('project/nine-lateral-law.json')['rows']
        cls.inputs = study.read('project/entry-inputs.json')['endpoints']

    def test_replay_and_controls(self):
        self.assertEqual(study.report(), self.data)
        self.assertIsNone(self.data['dynamicBalance'])
        self.assertIsNone(self.data['physicalFit'])
        self.assertCountEqual([(r['kg'], r['dt']) for r in self.rows],
                              [(kg, dt) for kg in (60, 120) for dt in (.00025, .0005)])
        for row, prior in zip(self.rows, self.fixed, strict=True):
            self.assertEqual((row['kg'], row['dt']), (prior['kg'], prior['dt']))
            self.assertEqual(row['floorHash'], prior['floorHash'])
            self.assertEqual([c['momentKgMm'] for c in row['cases']],
                             [c['momentKgMm'] for c in prior['cases']])
            centered, pos, neg = row['cases']
            self.assertAlmostEqual(centered['shiftMm'], 0.)
            self.assertAlmostEqual(centered['rollRad'], 0.)
            # Removing the previous common vertical force error requires
            # raising the eye midpoint slightly, even for the centered case.
            self.assertGreater(prior['centeredWeightResidualN'], 0.)
            self.assertGreater(centered['riseMm'], 0.)
            self.assertLess(prior['cases'][1]['actualVerticalDifferenceN'], 0.)
            self.assertGreater(pos['shiftMm'], 0.)
            self.assertLess(pos['rollRad'], 0.)
            self.assertGreater(pos['lineVerticalN'][1], pos['lineVerticalN'][0])
            self.assertAlmostEqual(pos['riseMm'], neg['riseMm'])
            for key in ('shiftMm', 'rollRad'):
                self.assertAlmostEqual(pos[key], -neg[key], places=8)
            for key in ('lineVerticalN', 'wallN'):
                self.assertAlmostEqual(centered[key][0], centered[key][1])
                for a, b in zip(pos[key], reversed(neg[key]), strict=True):
                    self.assertAlmostEqual(a, b)

    def test_projection(self):
        # Represent xy as a complex number so Im(conj(arm) * force) is
        # the moment about the eye midpoint. z remains at fixed depth.
        for row, prior, source in zip(self.rows, self.fixed, self.base['rows'], strict=True):
            law = self.inputs[str(row['kg'])]['cable']
            paid = prior['paidM']
            compliance = paid/law['ea_n'] + 1/law['termination_stiffness_n_per_m']
            weight = source['hold']['weightN']
            for case in row['cases']:
                center = complex(case['shiftMm'], case['riseMm'])/1000
                resultant = complex(0, -weight)
                normal = 0.
                local_com = complex(9.80665*case['momentKgMm']/1000/weight, row['comYM'])
                torque = -weight*(local_com*rect(1., case['rollRad'])).real
                for side, expected in zip((-1, 1), case['lineVerticalN'], strict=True):
                    arm = side * rect(self.base['eyeHalfM'], case['rollRad'])
                    end = complex(side*self.base['anchorHalfM'], prior['heightM'])
                    line = end - (center+arm)
                    span = hypot(abs(line), prior['depthM'])
                    self.assertGreater(span, paid)
                    scale = (span-paid)/compliance/span
                    force = scale*line
                    self.assertAlmostEqual(force.imag, expected, delta=1e-7)
                    recorded = case['linesN'][int(side == 1)]
                    components = (force.real, force.imag, scale*prior['depthM'], span*scale)
                    for f, n in zip(components, recorded, strict=True):
                        self.assertAlmostEqual(f, n, delta=1e-7)
                    resultant += force
                    normal += scale*prior['depthM']
                    torque += (arm.conjugate()*force).imag
                self.assertTrue(all(w > 0 for w in case['wallN']))
                self.assertAlmostEqual(normal, sum(case['wallN']), delta=1e-7)
                errors = (resultant.real, resultant.imag, torque)
                for actual, recorded in zip(errors, case['residual'], strict=True):
                    self.assertLess(abs(actual), 1e-7)
                    self.assertAlmostEqual(actual, recorded, delta=1e-8)

    def test_wall_reaction_bounds(self):
        a, b = self.base['eyeHalfM'], self.base['wallHalfM']
        for row in self.rows:
            for case in row['cases']:
                self.assertIsNone(case['pitchResidualNm'])
                self.assertIsNone(case['contactSolution'])
                rotation = rect(1., case['rollRad'])
                normal = sum(case['wallN'])
                line_moment = (case['linesN'][1][2]-case['linesN'][0][2])*a*rotation
                self.assertAlmostEqual(line_moment.imag, case['linePitchNm'])
                self.assertAlmostEqual(line_moment.real, (case['wallN'][1]-case['wallN'][0])
                                       *b*rotation.real)
                bounds = case['wallDifferenceRangeN']
                for h in (-1, 1):
                    # Reaction centroids at the ends of the assumed height range.
                    xl, xr = [(complex(s*b, h)*rotation).real for s in (-1, 1)]
                    right = (line_moment.real-xl*normal)/(xr-xl)
                    self.assertTrue(0 < right < normal)
                    difference = 2*right-normal
                    self.assertLess(min(abs(difference-d) for d in bounds), 1e-8)
                self.assertAlmostEqual(bounds[1]-bounds[0],
                                       2*normal*abs(rotation.imag)/(b*rotation.real))


if __name__ == '__main__':
    unittest.main()
