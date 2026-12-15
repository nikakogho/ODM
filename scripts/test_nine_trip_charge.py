"""Check signed charge, terminal energy and pack losses on paired motion runs."""
import json
from math import fsum
from pathlib import Path
import unittest

import numpy as np

from scripts import nine_trip_charge as study


ROOT = Path(__file__).resolve().parents[1]
TRACES = ROOT / 'tmp' / 'descent670'
ADDITIVE = ('drawAh', 'returnedAh', 'netAh', 'drawJ', 'returnedJ', 'netJ',
            'packJ', 'lossJ', 'reverseS')


def identity(row):
    return row['shape'], row['kg'], row['dt']


class TripCharge(unittest.TestCase):
    def test_signed_ticks(self):
        # Net reverse flow, one idle tick and nonzero losses in both directions.
        bus = np.array([[2, 48, 96, 100, .7, 9],
                        [-1, 51, -51, -50, .7, 9],
                        [0, 50, 0, 0, .7, 9],
                        [1, 49, 49, 50, .7, 9],
                        [-3, 53, -159, -150, .7, 9]])
        got = study.summarize(bus, .25)
        want = dict(drawAh=.75/3600, returnedAh=1/3600, netAh=-.25/3600,
                    drawJ=36.25, returnedJ=52.5, netJ=-16.25, packJ=-12.5,
                    lossJ=3.75, minA=-3, maxA=2, reverseS=.5)
        for k, value in want.items():
            self.assertAlmostEqual(got[k], value, places=12, msg=k)

    def test_bad_recordings(self):
        valid = np.array([[2, 48, 96, 100, .7, 9]])
        for column, value in [(2, 95), (3, np.inf), (4, np.nan)]:
            bad = valid.copy()
            bad[0, column] = value
            with self.subTest(column=column), self.assertRaises(ValueError):
                study.summarize(bad, .25)
        for data, dt in [(valid[:, :5], .25), (valid[:0], .25), (valid, 0)]:
            with self.assertRaises(ValueError):
                study.summarize(data, dt)

    def test_archive_conservation(self):
        archive = study.read(study.OUTPUT)
        self.assertEqual(archive['sources'], study.sources())
        for field in ('requiredCapacityAh', 'pricedReverseAcceptanceA', 'compatible', 'physicalFit'):
            self.assertIsNone(archive[field])
        reference = json.loads((ROOT / 'project/nine-region-motion.json').read_bytes())
        self.assertCountEqual(list(map(identity, archive['rows'])),
                              list(map(identity, reference['rows'])))
        self.assertEqual(len(archive['rows']), 4)
        for row in archive['rows']:
            trial, = [r['trial'] for r in reference['rows'] if identity(r) == identity(row)]
            self.assertEqual(row['rawHash'], trial['rawHash'])
            self.assertEqual(row['ticks'], round(24/row['dt']))
            self.assertEqual(row['capacityAh'], 9)
            full, up, down = (row[k] for k in ('full', 'ascent', 'descent'))
            self.assertAlmostEqual(full['packJ'], trial['packJ'], delta=1e-6)
            self.assertAlmostEqual(full['netAh'], 9*(row['initialSoc']-row['finalSoc']), delta=1e-10)
            self.assertAlmostEqual(row['grossPct'], 100*full['drawAh']/9)
            self.assertAlmostEqual(row['netPct'], 100*full['netAh']/9)
            for k in ADDITIVE:
                self.assertAlmostEqual(full[k], up[k]+down[k], places=9, msg=k)
            for phase in (full, up, down):
                for unit in ('J', 'Ah'):
                    self.assertAlmostEqual(phase['net'+unit],
                                           phase['draw'+unit]-phase['returned'+unit], places=9)
                self.assertAlmostEqual(phase['packJ'], phase['netJ']+phase['lossJ'], places=9)
                self.assertGreaterEqual(phase['lossJ'], 0)
            self.assertEqual(full['minA'], min(up['minA'], down['minA']))
            self.assertEqual(full['maxA'], max(up['maxA'], down['maxA']))

    def test_local_bus_recordings(self):
        archive = study.read(study.OUTPUT)
        files = {identity(row): TRACES / f"{row['shape']}-{round(1e6*row['dt'])}-bus.npy"
                 for row in archive['rows']}
        if not all(path.is_file() for path in files.values()):
            self.skipTest('Optional #670 local bus recordings absent')
        self.assertEqual(archive, study.report(TRACES))
        for row in archive['rows']:
            dt = row['dt']
            ticks = round(12/dt)
            bus = np.load(files[identity(row)], allow_pickle=False)
            self.assertEqual(bus.shape, (2*ticks, 6))
            self.assertTrue(np.all(bus[:, 5] == row['capacityAh']))
            self.assertEqual(row['initialSoc'], bus[0, 4])
            last = bus[-1, 4] - bus[-1, 0]*dt/(3600*bus[-1, 5])
            self.assertAlmostEqual(row['finalSoc'], last, places=14)
            for key, segment in [('full', bus), ('ascent', bus[:ticks]), ('descent', bus[ticks:])]:
                with self.subTest(case=identity(row), segment=key):
                    amps, volts, _, pack, _, _ = segment.T
                    # Recompute terminal energy from current and voltage rather than recorded watts.
                    watts = amps*volts
                    phase = row[key]
                    for unit, signal, scale in [('Ah', amps, dt/3600), ('J', watts, dt)]:
                        for label, part in [('draw', signal[signal > 0]),
                                            ('returned', -signal[signal < 0]), ('net', signal)]:
                            self.assertAlmostEqual(phase[label+unit], fsum(part)*scale, places=7)
                    self.assertAlmostEqual(phase['packJ'], fsum(pack)*dt, places=8)
                    self.assertAlmostEqual(phase['lossJ'], fsum(pack-watts)*dt, places=7)
                    self.assertEqual(phase['minA'], min(amps))
                    self.assertEqual(phase['maxA'], max(amps))
                    self.assertAlmostEqual(phase['reverseS'], np.count_nonzero(amps < 0)*dt)


if __name__ == '__main__':
    unittest.main()
