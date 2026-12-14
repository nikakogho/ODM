"""Offline regression checks for the virtual battery comparison."""
import unittest

from scripts import charge_replay as study


class Battery:
    battery_empty_ocv_v = 10.
    battery_pack_capacity_a_h = 2.
    battery_resistance_ohm = .1
    battery_discharge_limit_a = 5.
    battery_regen_limit_a = 3.
    regen_taper_start_v = 11.
    regen_cutoff_v = 12.

    def ocv_v(self,soc):
        return 10.+2*soc


class ReplayTests(unittest.TestCase):
    def test_first_interval_only(self):
        d = Battery()
        a = study.replay(d,1.,.1,[-5.,-10.])
        self.assertEqual(a['completed'],0)
        self.assertEqual(a['lastSoc'],1.)
        self.assertEqual(a['chargeJ'],0.)
        self.assertEqual(a['first']['unassignedStepJ'],.5)
        bound = study.fixed_bound(d,1.,.1,[-5.,-10.])
        self.assertEqual(bound['minimumMissingJ'],1.5)
        self.assertEqual(bound['ceilingW'],0.)

    def test_partial_acceptance_and_zero_bound(self):
        d = Battery()
        a = study.replay(d,.75,.1,[5.,-30.,-40.])
        self.assertEqual(a['completed'],1)
        self.assertEqual(a['first']['timeS'],.1)
        self.assertGreater(a['first']['acceptedW'],0)
        self.assertGreater(a['first']['unassignedW'],0)
        self.assertAlmostEqual(a['first']['acceptedW']+a['first']['unassignedW'],30.)
        # The static ceiling can exceed actual acceptance. A zero lower bound
        # alone cannot establish that all power demand was matched.
        self.assertEqual(study.fixed_bound(d,.75,.1,[-18.])['minimumMissingJ'],0.)
        self.assertIsNotNone(study.replay(d,.75,.1,[-18.])['first'])
        self.assertIsNone(study.replay(d,.75,.1,[-5.,6.])['first'])

    def test_archives(self):
        report = study.READ(study.OUTPUT)
        self.assertEqual(report['sources'],study.sources())
        self.assertEqual(report['plan'],study.PLAN)
        rows = report['rows']
        self.assertEqual(len(rows),10)
        self.assertEqual(sum(r['n'] for r in rows),764500)
        previous = study.READ(study.energy.OUTPUT)['rows']
        for r,old in zip(rows,previous,strict=True):
            self.assertEqual(r['traceHash'],old['traceHash'])
            self.assertEqual(r['sourceNumerical'],old['numerical'])
            self.assertLess(r['baseline']['maxCurrentErrorA'],1e-9)
            self.assertLess(r['baseline']['maxChargeError'],1e-10)
            self.assertEqual(r['baseline']['completed'],r['n'])
            self.assertEqual([a['start'] for a in r['trials']],study.PLAN['start'])
            for a in r['trials']:
                b = a['bound']
                self.assertLessEqual(b['minimumMissingJ'],b['offeredBusJ'])
                self.assertLessEqual(b['minSoc'],a['lastSoc'])
                if a['start']<(.965 if r['kg']==60 else .96):
                    self.assertIsNone(a['first'])
                    self.assertEqual(a['completed'],r['n'])
                    self.assertEqual(b['minimumMissingJ'],0.)
                    continue
                e = a['first']
                self.assertEqual(e['index'],a['completed'])
                self.assertEqual(e['timeS'],a['completed']*r['dt'])
                self.assertEqual(e['phase'],'ascent' if r['kg']==60 else 'lowering')
                self.assertAlmostEqual(e['unassignedStepJ'],r['dt']*(e['requestW']-e['acceptedW']))
                self.assertGreater(e['unassignedW'],1e-7)
                self.assertGreater(b['minimumMissingJ'],5.)
                if a['start']>=.98:
                    self.assertEqual(b['offeredBusJ'],b['minimumMissingJ'])
            if r['mode']=='control':
                loss, = [x for x in rows if (x['kg'],x['dt'],x['mode'])==(r['kg'],r['dt'],'loss')]
                for a,b in zip(r['trials'],loss['trials'],strict=True):
                    self.assertEqual(a['first'],b['first'])
        failed, = [r for r in rows if not r['sourceNumerical']]
        self.assertEqual((failed['kg'],failed['dt'],failed['mode']),(120,.0005,'loss'))
