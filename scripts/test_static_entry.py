"""Compare independent pose screens against the unoccupied hold reconstruction."""
import unittest

from scripts import static_entry as s


class StaticEntry(unittest.TestCase):
    def test_pitch(self):
        d = s.read(s.OUTPUT)
        self.assertEqual(d['sources'],s.sources())
        self.assertEqual(len(d['cases']),9)
        for r in d['cases']:
            self.assertEqual(tuple(p['share'] for p in r['points']),s.FRACTIONS)
            self.assertEqual([p['bandPossible'] for p in r['points']],[True]*4+[r['kg']!=60,False,False])
            for p in r['points']:
                self.assertFalse(p['pitchPossible'])
                self.assertAlmostEqual(sum(p['loadsN']),p['wallN'],places=6)
                if p['groundN']:
                    self.assertAlmostEqual(p['neededMm']*p['groundN']/1000,p['pitchNm'])
                    a,b = p['bandMm']
                    self.assertEqual(a<=p['neededMm']<=b,p['bandPossible'])
                else:
                    self.assertIsNone(p['neededMm'])
                    self.assertAlmostEqual(p['bandErrorNm'],abs(p['pitchNm']))

    def test_holds(self):
        data = s.read(s.hold.OUTPUT)
        self.assertEqual(data['sources'],s.hold.sources())
        self.assertEqual(len(data['rows']),18)
        for r in s.read(s.OUTPUT)['cases']:
            pair = [a for a in data['rows'] if a['kg']==r['kg'] and a['profile']==r['profile']]
            self.assertEqual([x['dt'] for x in pair],s.hold.PLAN['steps'])
            for a in pair:
                self.assertAlmostEqual(a['downMm'],r['downMm'])
                self.assertAlmostEqual(a['pitchNm'],r['points'][-1]['pitchNm'],places=6)
                self.assertAlmostEqual(a['shiftMm'],r['points'][-1]['moveMm'],places=6)
                self.assertAlmostEqual(a['startMm'],0.,places=6)
                self.assertEqual(len(a['samplesMm']),81)
                self.assertAlmostEqual(a['endMm'],a['samplesMm'][-1],delta=1e-6)
            self.assertAlmostEqual(pair[0]['lowMm'],pair[1]['lowMm'],delta=.01)


if __name__=='__main__':
    unittest.main()
