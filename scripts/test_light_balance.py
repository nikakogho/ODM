"""Check mass isolation, reference integrity, contact settings and shape exclusions."""
import json
from itertools import product
import unittest
from scripts import light_balance as study


class LightTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = study.m.read(study.ref.OUTPUT)
        cls.data = study.m.read(study.OUTPUT)

    def test_inputs(self):
        self.assertEqual(self.base['sources'],study.ref.hashes())
        self.assertEqual(self.data['sources'],study.hashes())
        known = {v['kg']:v for v in study.cargo.matched_controls()}
        self.assertEqual(len(self.base['rows']),6)
        for wearer in (60,80,120):
            x,y = [study.ref.config(wearer,t) for t in (40,30)]
            self.assertEqual(x.pop('equipment'),dict(mass_kg=40,lower_fraction=.4))
            self.assertEqual(y.pop('equipment'),dict(mass_kg=30,lower_fraction=.2))
            self.assertEqual(x,y)
            for t in (40,30):
                v, = [r for r in self.base['rows'] if r['gear']==t and r['reference']['kg']==wearer]
                r = v['reference']
                self.assertEqual(r['reproduced'],t==40)
                if t==40:
                    self.assertEqual(r['initialization'],known[wearer]['initialization'])
                    self.assertEqual(r['settingHash'],known[wearer]['settingHash'])
                self.assertAlmostEqual(r['upperKg'],wearer*.45+24)
                self.assertAlmostEqual(r['lowerKg'],wearer*.55+t-24)
                self.assertLess(v['check']['positionErrorM'],5e-6)

    def test_trials(self):
        rows = self.data['rows']
        study.control(rows,study.m.read(study.packed.OUTPUT))
        self.assertEqual([(r['wearer'],r['gear'],r['profile'],r['placedKg']) for r in rows],
                         list(product((60,80,120),(40,30),study.PROFILES,(23.26,23.46))))
        for r in rows:
            self.assertEqual([v['mm'] for v in r['trials']],list(range(-20,21,5)))
            hits = [v['solution'] for v in r['trials'] if v['solution']]
            self.assertEqual(len(hits),r['passed'])
            self.assertEqual(max(t['share'] for t in hits),r['best'])
            for v in r['trials']:
                a,b,c = v['moments']
                self.assertEqual(bool(v['solution']), a*b<=0 or b*c<=0)
            for t in hits:
                self.assertGreaterEqual(t['share'],.10)
                self.assertGreater(t['wallGapMm'],0)
                self.assertLess(max(t['residuals'].values()),1e-7)
                self.assertLess(t['wrenchError'],1e-7)
                self.assertLess(t['tipErrorM'],1e-8)
                self.assertLess(abs(t['verticalMm']),1e-7)
        self.assertEqual([sum(r['passed'] for r in rows if r['gear']==t) for t in (40,30)], [150,161])

    def test_shapes(self):
        checks = self.data['geometry']
        self.assertEqual(len(checks),26)
        for p in study.m.read('project/rig-profiles.json')['profiles']:
            for n in (28,56):
                r, = [r for r in checks if r['profile']==p['id'] and r['mesh']==n]
                if r['profile']=='short':
                    self.assertEqual(r['count'],0)
                    self.assertFalse(r['standing'])
                else:
                    self.assertEqual(r['count'],17)
                    for pair in ([4,'L yoke'],[5,'R yoke']):
                        self.assertIn(pair,r['standing'])

    def test_replay(self):
        self.assertEqual(self.data,json.loads(json.dumps(study.report())))
