"""Pin the two stationary starts and verify the static to moving handoff."""
import unittest
from scripts import nine_hold as h


class Hold(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = h.b.read(h.OUTPUT)
        cls.rows = cls.data['rows']

    def test_cases(self):
        self.assertEqual(self.data['sources'],h.sources())
        self.assertCountEqual([(t['shape'],t['kg'],t['branch'],t['dt']) for t in self.rows],h.jobs())
        self.assertEqual(len(self.rows),22)
        self.assertEqual(len(set(t['endHash'] for t in self.rows)),22)
        self.assertEqual(self.data['seconds'],4)
        self.assertTrue(self.data['passed'])
        for key in ('disturbedHold','ascent','armClearance'):
            self.assertIsNone(self.data[key])

    def test_fresh_transfer(self):
        with h.p.h.run.replay.inputs() as folders:
            for case in h.d.prepare():
                for branch in h.BRANCHES:
                    name,kg = case[0],case[1].kg
                    cfg,tips,state,rows = h.setup(case,branch,folders['reference'],h.STEP)
                    same = [r for r in self.rows if (r['shape'],r['kg'],r['branch'])==(name,kg,branch)]
                    self.assertEqual(len(same),2 if (name,kg) in h.CORNERS else 1)
                    self.assertEqual(cfg['equipment']['mass_kg'],30.)
                    self.assertEqual(cfg['person']['mass_kg'],kg)
                    for r in same:
                        self.assertEqual(h.entry.prior.DIGEST(cfg),r['adjustedHash'])
                        self.assertEqual(list(map(list,tips)),r['tips'])
                        self.assertEqual(rows,r['staticRowsN'])
                        self.assertEqual([cfg['geometry'][s+'_eye_lower_local_m']
                                          for s in ('left','right')],r['eyes'])
                        self.assertAlmostEqual(r['eyes'][1][0]-r['eyes'][0][0],1.03453629545)
                        for a,v in zip(r['initial']['loadsN'],[x/2 for x in rows for _ in range(2)],strict=True):
                            self.assertAlmostEqual(a,v,places=7)

    def test_drift(self):
        self.assertEqual(sum(r['peak']['checks'] for r in self.rows),520022)
        for r in self.rows:
            self.assertEqual(r['peak']['checks'],5*round(4/r['dt'])+1)
            self.assertTrue(r['passed'] and r['ready'] and r['continuous'] and all(r['gates'].values()))
            self.assertFalse(r['lossTicks'] or r['badChecks'])
            for k in ('pitchNm','errorN'):
                self.assertLess(abs(r['initial'][k]),1e-7)
            for k in ('positionM','rotationChord','loadN'):
                self.assertLess(r['peak'][k],1e-9)
            self.assertGreater(r['peak']['minPointN'],23.85)
