"""Check signed return energy using the archived reports, without raw replay files."""
from itertools import product
import unittest

from scripts import nine_loss_cross as study


TERMS = ('dcJ', 'differentialWorkJ', 'driveLossJ', 'rotorJ')
# Return work and drive loss (J), independently differenced from the paired
# 24 s and 12 s raw records. Order within each pair is 250 then 500 microseconds.
REFERENCE = {
    (60, 'control'): ((-409.927674, 462.299006), (-409.927889, 462.296539)),
    (60, 'revised'): ((-410.114735, 463.064380), (-410.114839, 462.892285)),
    (120, 'control'): ((-710.040895, 1007.718337), (-710.041290, 1007.708722)),
    (120, 'revised'): ((-710.502522, 1006.211271), (-710.502746, 1006.205083)),
}
STEPS = (.00025, .0005)


class LossCross(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.rows = cls.data['rows']
        cls.archived = {}
        for filename in ('project/nine-row-motion.json', 'project/nine-row-heavy-motion.json'):
            report = study.read(filename)
            for row in report['rows']:
                cls.archived[report['kg'], row['case'], row['dt']] = row

    def test_paired_evidence(self):
        self.assertEqual(self.data['sources'], study.sources())
        self.assertEqual(self.data['shape'], 'short')
        self.assertEqual(self.data['intervalS'], [12, 24])
        for key in ('pricedDrive', 'acceptedEnergyJ'):
            self.assertIsNone(self.data[key])
        self.assertCountEqual([(r['kg'], r['case'], r['dt']) for r in self.rows],
                              product((60, 120), ('control', 'revised'), STEPS))
        self.assertEqual(len({r['rawHash'] for r in self.rows}), 8)
        for r in self.rows:
            base = self.archived[r['kg'], r['case'], r['dt']]
            self.assertEqual(base['rawHash'], r['rawHash'])
            self.assertEqual(base['gearKg'], r['gearKg'])
            self.assertAlmostEqual(r['gearKg'], 30.511495584)
            self.assertEqual(base['summary']['stage'], 'complete')

    def test_invalid_ledgers(self):
        example = dict(dcJ=2., differentialWorkJ=-10., driveLossJ=11., rotorJ=1.)
        study.check_balance(example)
        for changes in (dict(rotorJ=0.), dict(differentialWorkJ=10.),
                        dict(dcJ=float('nan')), dict(driveLossJ=-1., dcJ=-10.)):
            with self.assertRaises(ValueError):
                study.check_balance({**example, **changes})

    def test_signed_balance(self):
        for r in self.rows:
            a, t, delta = r['ascent'], r['trip'], r['change']
            for key in TERMS:
                self.assertAlmostEqual(a[key] + delta[key], t[key], delta=1e-9)
            for ledger in (a, t, delta):
                self.assertAlmostEqual(sum(ledger[k] for k in TERMS[1:]), ledger['dcJ'], delta=1e-9)
            work, loss = REFERENCE[r['kg'], r['case']][STEPS.index(r['dt'])]
            self.assertAlmostEqual(delta['differentialWorkJ'], work, delta=1e-6)
            self.assertAlmostEqual(delta['driveLossJ'], loss, delta=1e-6)
            self.assertGreater(a['differentialWorkJ'], 0)
            self.assertGreater(delta['dcJ'], 0)
            self.assertLess(abs(delta['rotorJ']), 1e-8)

    def test_terminal_cross_check(self):
        for r in self.rows:
            base = self.archived[r['kg'], r['case'], r['dt']]
            self.assertGreater(base['packJ'], r['trip']['dcJ'])
            if r['kg'] == 120:
                self.assertAlmostEqual(base['packJ'] - base['packLossJ'], r['trip']['dcJ'])
                for phase, part in zip(base['phases'], ('ascent', 'change'), strict=True):
                    self.assertAlmostEqual(phase['drawJ'] - phase['returnedJ'], r[part]['dcJ'])

    def test_zero_and_reversed_flow(self):
        for r in self.rows:
            delta = r['change']
            mechanical = delta['differentialWorkJ'] + delta['rotorJ']
            def balance(percent):
                return mechanical + (1 - percent/100) * delta['driveLossJ']

            crossing = r['crossoverPercent']
            self.assertAlmostEqual(balance(crossing), 0, delta=1e-9)
            self.assertGreater(balance(crossing - .01), 0)
            self.assertLess(balance(crossing + .01), 0)
            self.assertCountEqual([s['reductionPercent'] for s in r['scenarios']], (0, 20, 40))
            for s in r['scenarios']:
                cut = s['reductionPercent']
                self.assertAlmostEqual(s['netDcJ'], balance(cut), delta=1e-9)
                self.assertEqual(s['netDcJ'] < 0, cut == 40 or (cut == 20 and r['kg'] == 60))


if __name__ == '__main__':
    unittest.main()
