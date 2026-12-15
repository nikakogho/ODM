"""Keep rejected positions, alternate starts and identical moving prefixes."""
import unittest
from scripts import nine_infer_return as replay

b,inv = replay.b,replay.cases.inv


class Observed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = b.read(replay.survey.OUTPUT)
        cls.trips = b.read(replay.OUTPUT)

    def test_controls(self):
        self.assertEqual(self.trips['sources'],replay.sources())
        for d in (self.data,self.trips):
            self.assertIsNone(d['validatedRange'])
            self.assertIsNone(d['sensorAccuracy'])
        self.assertEqual(len(self.data['studies']),5)
        for study in self.data['studies']:
            start = study['start']
            for method in ('forces','pitch','floor'):
                candidates = inv.feasible(start['roots'][method])
                flat, = [q for q in candidates if q['mode']=='flat']
                self.assertLess(abs(flat['errorMm']),1e-6)
                if method!='floor':
                    self.assertTrue(any(r['mode']=='rear' for r in candidates))
            self.assertEqual(len(study['readings']),2)
            for v in study['readings']:
                self.assertFalse(inv.feasible(v['roots']['forces']))
                q, = inv.feasible(v['roots']['pitch'])
                self.assertEqual(q['mode'],v['pivot'])
                self.assertLess(abs(q['errorMm']),.041)
                self.assertLess(abs(q['floorErrorN']),.04)
                self.assertLess(abs(q['pitchNm']),1e-7)
                floor = inv.feasible(v['roots']['floor'])
                if study['kg']==60:
                    self.assertFalse(floor)
                else:
                    self.assertEqual(len(floor),1)
                    self.assertGreater(abs(floor[0]['pitchNm']),3)
                    self.assertLess(abs(floor[0]['floorErrorN']),1e-7)

    def test_hidden_position(self):
        cfg,m,*_ = replay.ref.cases.transfer()
        obs = self.data['studies'][-1]['readings'][-1]
        roots = inv.estimate(m,cfg,obs)
        fake = dict(obs,locationM=-1,location=-1,pivot='rear',estimateMm=0)
        self.assertEqual(roots,inv.estimate(m,cfg,fake))
        other = inv.estimate(m,cfg,dict(fake,loadN=obs['loadN']+1))
        self.assertEqual([q['positionM'] for q in roots['pitch']],
                         [q['positionM'] for q in other['pitch']])
        self.assertFalse(inv.feasible(other['floor']))

    def test_ambiguity(self):
        for obs in self.data['studies'][-1]['readings']:
            a,b,c = obs['sensitivity']
            self.assertFalse(inv.feasible(a['candidates']))
            p, = inv.feasible(b['candidates'])
            q, = inv.feasible(c['candidates'])
            self.assertGreater(q['errorMm']-p['errorMm'],2)
            self.assertLess(abs(q['lineDeltaMm']-p['lineDeltaMm']),.31)

    def test_returns(self):
        control = b.read(replay.ref.OUTPUT)
        self.assertEqual(len(self.trips['rows']),2)
        for row in self.trips['rows']:
            exact, = [r['rows'][1]['motion'] for r in control['results'] if r['dt']==row['dt']]
            pitch,floor = [row['results'][k]['motion'] for k in ('pitch','floor')]
            for v in (pitch,floor):
                self.assertEqual(v['prefixHash'],exact['prefixHash'])
                self.assertIsNone(v['stop'])
                self.assertEqual(v['endS'],24)
                self.assertLessEqual(v['load']['minFraction'],v['load']['endFraction'])
            self.assertGreater(pitch['load']['endFraction'],floor['load']['endFraction'])
            self.assertTrue(.996<pitch['load']['endFraction']<.998)
            self.assertTrue(.96<floor['load']['endFraction']<.98)
            offsets = {v['change']:inv.feasible(v['roots']) for v in row['sensitivity']
                       if v['field']=='paidMm'}
            self.assertFalse(offsets[-.1])
            self.assertGreater(offsets[.3][0]['errorMm'],2)
