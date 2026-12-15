"""Offline controls for the effect of receiving a contact signal late."""
from itertools import product
import unittest

from scripts import nine_delay as study, nine_delay_cases as cases, test_nine_contact as prior


class Delivery(unittest.TestCase):
    def test_wait_then_use_the_same_clock(self):
        for dt in (.00025,.0005):
            first = 21.375
            delivered = first+.02
            self.assertIsNone(cases.arrival(None,dt))
            self.assertAlmostEqual(cases.arrival(first,dt), delivered)
            for t in (first, delivered-dt, delivered, delivered+.025, delivered+.175, 22.):
                self.assertEqual(cases.phase(t,None,dt), (t,1.))
                tau, rate = cases.phase(t,first,dt)
                expected = cases.clock(t,delivered)
                self.assertAlmostEqual(tau, expected[0], places=10)
                self.assertAlmostEqual(rate, expected[1], places=10)

    def test_reject_unrepresentable_delay(self):
        with self.assertRaises(ValueError):
            cases.arrival(21.,.003)

    def test_reject_observation_before_contact(self):
        with self.assertRaisesRegex(ValueError, 'Early sample'):
            study.comparison(folder=None,archive=None,kg=60,dt=.0005,sample_tick=1)


class DelayedSignal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = study.read(study.OUTPUT)
        cls.rows = cls.report['rows']
        cls.original = {(r['kg'], r['dt'], r['policy']): r
                        for r in study.read('project/nine-contact.json')['rows']}
        cls.by_key = {(r['kg'], r['dt'], r['policy']):r for r in cls.rows}

    # Apply the identical event, impulse, support and bound checks to all
    # three policies, including recalculating the first bin from the loads.
    test_contact_intervals_and_impulse = prior.ContactComparison.test_contact_intervals_and_impulse
    test_first_quarter_second = prior.ContactComparison.test_first_quarter_second
    test_stop_and_hold = prior.ContactComparison.test_stop_and_hold
    test_clearance_scope = prior.ContactComparison.test_clearance_scope

    def test_evidence_and_controls(self):
        self.assertEqual(self.report['sources'], study.sources())
        self.assertEqual(self.report['shape'], 'short')
        self.assertEqual(self.report['delayS'], .020)
        self.assertEqual(self.report['fresh'], ['delayed'])
        self.assertCountEqual(self.report['reused'], ('missed','instant'))
        for key in ('physicalFit', 'pricedDrive', 'rangeValidated'):
            self.assertIsNone(self.report[key])
        self.assertEqual(len(self.rows), 12)
        self.assertCountEqual(self.by_key, product((60,120), (.00025,.0005),
                                                   ('missed','instant','delayed')))
        for (kg, dt, policy), row in self.by_key.items():
            reference = self.original[kg,dt,'slower' if policy=='instant' else 'matched']
            if policy!='delayed':
                for key, value in reference.items():
                    if key!='policy':
                        self.assertEqual(row[key], value, key)
            else:
                for key in ('body','gearKg','order','stepMm','planeMm','pairedRawHash',
                            'matchM','target','referenceM','ascentHash'):
                    self.assertEqual(row[key], reference[key], key)
                for key in ('rawHash','observationHash'):
                    self.assertRegex(row[key], r'^[0-9a-f]{64}$')
                    for old in ('matched','slower'):
                        self.assertNotEqual(row[key], self.original[kg,dt,old][key])

    def test_signal_and_controller_clocks(self):
        # Solver and command clocks have different tick periods. The command
        # for a sampled tick is issued after that tick's floor force is read.
        for (kg, dt, policy), row in self.by_key.items():
            base = self.by_key[kg,dt,'missed']
            trigger = row['trigger']
            touch = next(e for e in row['events'] if e['s']>=12 and e['mode']!='free')
            self.assertEqual(trigger['contactS'], touch['s'])
            self.assertEqual(trigger['loadN'], touch['loadN'])
            self.assertEqual(touch['s'], base['summary']['firstS'])
            if policy=='missed':
                self.assertIsNone(row['arrivalS'])
                self.assertIsNone(trigger['actionS'])
                self.assertIsNone(trigger['commandS'])
                continue
            first = round(touch['s']/dt)
            arrival = first + (round(.020/dt) if policy=='delayed' else 0)
            period = round(.005/dt)
            command = (arrival//period + 1)*period
            self.assertAlmostEqual(row['arrivalS'], arrival*dt, places=10)
            self.assertAlmostEqual(trigger['actionS'], (arrival+1)*dt, places=10)
            self.assertAlmostEqual(trigger['commandS'], command*dt, places=10)
            n = command-first+1
            self.assertEqual(row['landingLoadsN'][:n], base['landingLoadsN'][:n])
            self.assertNotEqual(row['landingLoadsN'][n:], base['landingLoadsN'][n:])
            self.assertEqual([e for e in row['events'] if round(e['s']/dt)<=command],
                             [e for e in base['events'] if round(e['s']/dt)<=command])
            if policy=='delayed':
                # The first gap has already ended before this signal arrives.
                first_gap = base['summary']['gaps'][0]
                self.assertLess(first_gap[1], arrival)
                self.assertEqual(row['summary']['gaps'][0], first_gap)
                instant = self.by_key[kg,dt,'instant']['trigger']
                self.assertAlmostEqual(trigger['commandS']-instant['commandS'], .020)

    def test_recorded_tradeoff(self):
        for kg, dt in product((60,120), (.00025,.0005)):
            instant, late, missed = (self.by_key[kg,dt,p] for p in ('instant','delayed','missed'))
            s = late['summary']
            self.assertEqual(s['stage'], 'complete')
            self.assertEqual(len(s['gaps']), 2)
            self.assertLess(instant['summary']['freeMs'], s['freeMs'])
            self.assertLess(s['freeMs'], missed['summary']['freeMs'])
            for window in ('impulse50Ns','impulse250Ns'):
                self.assertLess(instant[window], late[window])
                self.assertLess(late[window], missed[window])
            self.assertEqual(s['lowPercent']<missed['summary']['lowPercent'], kg==60)


if __name__=='__main__':
    unittest.main()
