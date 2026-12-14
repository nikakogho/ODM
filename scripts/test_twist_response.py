"""Recheck the original deadline, shared inputs and observed hold history."""
import unittest

from scripts import twist_response as t


class Extended(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = t.READ(t.OUTPUT)
        cls.old = {(v['sign'],v['dt']):v for v in t.READ(t.prior.OUTPUT)['rows']
                   if v['kg']==60 and v['mode']=='shared' and v['sign']}

    def test_matching(self):
        self.assertEqual(self.d['sources'],t.sources())
        self.assertEqual(self.d['plan'],t.cases.PLAN)
        self.assertEqual(len(self.d['rows']),4)
        self.assertEqual({(r['sign'],r['dt']) for r in self.d['rows']},set(self.old))
        for r in self.d['rows']:
            old = self.old[r['sign'],r['dt']]
            self.assertFalse(old['passed'] or r['originalPassed'])
            self.assertEqual(old['endS'],14)
            for field in ['mode','kg','startHash','initialHash','inputHash','prefix','appliedImpulseNms']:
                self.assertEqual(old[field],r[field])
            n = round(14/r['dt'])
            self.assertEqual(r['matched'],dict(frames=701,sensors=702,controller=2801,states=n+1,actions=n))
            self.assertTrue(r['energyPass'])
            self.assertEqual(r['fault'],'NONE')
            self.assertGreater(r['endS'],14)
            self.assertLessEqual(r['endS'],28)

    def test_rates(self):
        for r in self.d['rows']:
            h = r['hold']
            self.assertEqual(h['limit'],.03)
            self.assertEqual(h['duration'],1)
            self.assertEqual(h['endS'],r['endS'])
            self.assertEqual(h['completed'],h['lastHoldS']>=h['duration'])
            self.assertLess(h['early']['bestHoldS'],1)
            self.assertGreater(h['early']['yaw'],h['limit'])
            self.assertEqual(h['early']['spin'],max(v['spin'] for v in h['windows'][:3]))
            self.assertEqual(h['late']['endS'],h['endS'])
            self.assertEqual(sum(v['samples'] for v in h['windows']),round((h['endS']-11)/t.STEP))
            clock = 11
            for v in h['windows']:
                self.assertEqual(v['startS'],clock)
                clock = v['endS']
                self.assertEqual(v['samples'],round((clock-v['startS'])/t.STEP))
                self.assertGreaterEqual(v['spin'],v['yaw'])
                self.assertEqual(v['yaw'],max(v['lower'],v['upper']))
                self.assertGreaterEqual(v['spinFailures'],v['yawFailures'])
                self.assertLessEqual(v['spinFailures']+v['otherFailures'],v['samples'])
                self.assertLessEqual(v['bestHoldS'],h['bestHoldS'])
            self.assertEqual(clock,h['endS'])

    def test_timer_rejects_mismatch(self):
        series = [[j*t.STEP,0,.04,0,0,.04,0,1,False,0] for j in range(2000,3201)]
        data = dict(history=[dict(t=16)],raw=dict(frames=[]))
        self.assertEqual(t.hold(data,series)['bestHoldS'],0)
        series[-1][-1] = .75
        with self.assertRaises(AssertionError):
            t.hold(data,series)
        series[-1][-2:] = [True,.005]
        with self.assertRaisesRegex(ValueError,'Invalid hold timer'):
            t.hold(data,series)

    def test_original_deadline_separate_from_extension(self):
        self.assertEqual(len(self.d['pairs']),2)
        for p in self.d['pairs']:
            self.assertTrue(p['full']['agreement'])
            self.assertTrue(p['passed'])
        for r in self.d['rows']:
            h = r['hold']
            self.assertTrue(h['completed'] and r['passed'])
            self.assertLess(h['late']['spin'],h['early']['spin'])
            self.assertGreater(h['late']['spin'],h['limit'])
            self.assertGreater(h['endS'],27)
            self.assertEqual(h['lastHoldS'],1)
            self.assertEqual(h['finalSecond']['samples'],200)
            self.assertLessEqual(h['finalSecond']['spin'],h['limit'])
            self.assertEqual(h['finalSecond']['spinFailures'],0)
            self.assertGreater(h['late']['yawFailures'],0)
            self.assertEqual(sum(w['otherFailures'] for w in h['windows']),0)
