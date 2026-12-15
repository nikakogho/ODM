"""Public controls for the arm transfer without the private motion sample."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT/f'project/nine-{name}.json').read_bytes())


def midpoint(rows):
    event, = [e for r in rows if r['kg']==60 and r['shape']=='short'
              for g in r['results'] if g['label']=='second'
              for e in g['events'] if e['index']==3708 and e['mode']==2]
    return event


class Transfer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = read('span-transfer')
        cls.quarter,cls.full,*cls.holds = cls.d['rows']

    def compare_hits(self,obs,expected):
        self.assertEqual([h['i'] for h in obs],[12,15])
        for a,b in zip(obs,expected,strict=True):
            self.assertEqual((a['i'],a['part']),(b['i'],b['part']))
            self.assertAlmostEqual(a['gap'],b['gap'],places=7)

    def test_historical_controls(self):
        self.assertEqual((self.d['clip'],self.d['frame'],self.d['shape'],self.d['kg']),
                         ('01_04',3708,'short',60))
        for study in read('radii')['studies']:
            mesh = str(study['mesh'])
            if mesh in ('64','128'):
                old = midpoint(study['rows'])
                self.compare_hits(self.quarter[mesh][2]['torso']['hits'],
                                  [h for h in old['hits'] if h['gap']<=10])
        levels = midpoint(read('levels')['rows'])
        origin, = [v for v in levels['walls'] if v['level']==100]
        self.assertAlmostEqual(self.full['64'][2]['torso']['wallGapMm'],origin['gap'])
        self.compare_hits(self.full['64'][2]['held']['hits'],midpoint(read('both')['rows'])['hits'])
        for mesh in ('64','128'):
            for a,b in zip(self.quarter[mesh],self.full[mesh],strict=True):
                self.assertAlmostEqual(a['torso']['wallGapMm'],b['held']['wallGapMm'],places=7)

    def test_paired_geometry(self):
        self.assertCountEqual([(h['dt'],h['momentKgMm']) for h in self.holds],
                              product((.00025,.0005),(0.,65.8,-65.8)))
        for h in self.holds:
            self.assertLess(max(h['errorMm'].values()),1e-7)
            self.assertLess(h['anchorErrorMm'],1e-7)
            self.assertAlmostEqual(h['jointHeightMm']-self.quarter['jointHeightMm'],505.86,places=2)
            for mesh in ('64','128'):
                for mode,c in enumerate(h[mesh]):
                    self.assertEqual(set(c['wristMissMm']),{'L','R'})
                    self.assertTrue(all(87<m<143 for m in c['wristMissMm'].values()))
                    self.assertIsNone(c['held'])
                    torso = c['torso']
                    self.assertEqual(torso['wallPart'],'L hand')
                    self.assertEqual(torso['wallGapMm']>0,mode<2)
                    hits = torso['hits']
                    self.assertEqual([x['i'] for x in hits],[12,15] if mode==2 else [])
                    for x,kind in zip(hits,('fixed','projected')):
                        link = self.d['links'][x['i']]
                        self.assertEqual((link['end'],link['name'],x['part']),(kind,'upperTip','L hand'))
                        self.assertLess(x['gap'],self.d['radiusMm'])
                for i in (0,2):
                    self.assertEqual(h[mesh][i]['wristMissMm'],h[mesh][i+1]['wristMissMm'])

    def test_scope(self):
        self.assertEqual(self.d['modes'],['original','turn','midpoint','both'])
        self.assertEqual((self.d['radiusMm'],self.d['lineRadiusMm']),(10,5.5))
        for k in ('physicalFit','loadedMotion','gripKnown'):
            self.assertIsNone(self.d[k])
        for path,digest in self.d['sources'].items():
            self.assertEqual(sha256((ROOT/path).read_bytes()).hexdigest(),digest,path)
