"""Check pairing across poses, already flagged cases and both ring meshes."""
import unittest

from scripts import band_turn as study


class BandTurn(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)

    def test_controls(self):
        d = self.data
        self.assertEqual(d['sources'],study.sources())
        self.assertEqual((d['drawings'],d['alreadyLower']),(64,2))
        self.assertIsNone(d['loadedMotion'])
        self.assertIsNone(d['fitVerified'])
        old = study.read(study.prior.OUTPUT)
        for name in ('step','turn'):
            for group in ('apart','disagree','overlap','all'):
                for g in study.prior.GRIDS:
                    self.assertEqual(d[name][group][g]['rule'],old[name][group][g]['direct'])

    def test_partitions(self):
        for name,total in [('standing',64),('step',64),('turn',1600),('sequence',1728)]:
            part = self.data[name]
            groups = [part[k] for k in ('apart','overlap','disagree')]
            self.assertEqual(sum(r['n'] for r in groups),total)
            for g in ('28','56','common'):
                for k in ('rule','lower','added','removed'):
                    self.assertEqual(part['all'][g]['any'][k],sum(r[g]['any'][k] for r in groups))
                for r in groups:
                    for v in [r[g]['any'],*r[g]['byName'].values()]:
                        self.assertEqual(v['lower']-v['rule'],v['added']-v['removed'])
                    self.assertLessEqual(r['common']['any']['lower'],r['both']['lower'])
                    self.assertLessEqual(r['both']['lower'],r['either']['lower'])

    def test_turn(self):
        t = self.data['turn']['apart']
        self.assertEqual(t['n'],1428)
        self.assertEqual((t['both']['rule'],t['both']['lower'],t['both']['added']),(90,47,0))
        self.assertEqual(t['both']['drawings'],dict(rule=49,lower=19,removed=30,added=0))
        for g,remaining,new in [('28',5,0),('56',6,1)]:
            self.assertEqual(t[g]['byName'][study.TARGET],dict(rule=45,lower=remaining,removed=45-remaining,added=0))
            self.assertEqual(t[g]['newPair'],new)
            self.assertEqual(t[g]['any']['added'],0)
        self.assertEqual(self.data['turn']['overlap']['common']['newPair'],3)
        self.assertEqual(self.data['standing']['apart']['both']['lower'],2)
        self.assertEqual(self.data['step']['apart']['either']['lower'],0)

    def test_recheck(self):
        for g,check in self.data['recheck'].items():
            self.assertEqual((check['n'],check['overlap']),(1,0))
            self.assertEqual(check['byName'][study.TARGET]['lower'],1)
            self.assertEqual(check['newPair'],int(g!='28'))
            if g!='28':
                self.assertEqual(check['byName']['R hip / R thigh']['added'],1)

    def test_hidden_pair(self):
        changes = study.counts([({'a','b'},{'c','b'}),({'a'},set())])
        self.assertEqual(changes['newPair'],1)
        self.assertEqual(changes['lostPair'],2)
        self.assertEqual(changes['any'],dict(rule=2,lower=1,removed=1,added=0))
        self.assertEqual(changes['byName']['c']['added'],1)
        self.assertEqual(changes['byName']['b']['removed'],0)
