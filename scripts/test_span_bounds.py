"""Recompute the force deficits by solving for the top contact's required load."""
import json
import math
import unittest

from scripts import span_bounds as study


class Bounds(unittest.TestCase):
    def test_reproduce(self):
        data = json.loads((study.STUDY/'summary.json').read_bytes())
        self.assertEqual(data,study.report())
        self.assertEqual(sum(r['frames'] for r in data['cases']),3*3697)
        self.assertEqual([(r['kg'],r['sign'],r['split']['count'],r['unloaded']['count'])
                          for r in data['cases'] if r['split']['count']],[(110,1,132,0),(120,1,423,49)])
        self.assertTrue(all(r['height']['count']==0 for r in data['cases']))

    def test_independent_load_balance(self):
        runs = json.loads(study.REPLAY.read_bytes())['runs']
        for run in runs:
            for f in run['frames']:
                t = f['t']
                pitch = (1-math.cos(math.pi*min(1.,max(0.,t-1.5))))/2
                for sign in (-1,0,1):
                    tau = sign*run['person_kg']*9.80665*.025*pitch
                    limits = study.demand(f,tau,self.law)
                    height = f['high_contact'][1]-f['low_contact'][1]
                    upper = f['high_n']+tau/height
                    lower = f['low_n']-tau/height
                    for gate,share in [('split',.1),('unloaded',0)]:
                        short = max(0,share*(lower+upper)-min(lower,upper),max(lower,upper)-1200.)
                        self.assertAlmostEqual(short*height,limits[gate],delta=1e-9)
                    centre = f['cop'][1]-f['com'][1]+tau/f['wall_n']
                    self.assertLessEqual(abs(centre),.48)

    @classmethod
    def setUpClass(cls):
        cls.law = study.study.span_replay.contact_law()
