"""Offline regression checks for the matched lower-mass comparison."""
from itertools import product
import unittest

from scripts import light_pulse_response as report


class LightPulse(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = report.READ(report.OUTPUT)
        cls.ref = report.READ(report.base.OUTPUT)
        cls.starts = {(v['kg'],v['dt']):v for v in cls.d['starts']}

    def test_starts(self):
        self.assertEqual(self.d['sources'],report.sources())
        self.assertEqual(self.d['plan'],report.cases.PLAN)
        self.assertEqual(report.cases.eligible(self.d['starts']),[60,120])
        self.assertEqual(self.d['eligible'],[60,120])
        for (kg,dt),row in self.starts.items():
            d = row['derived']
            self.assertEqual(d['total_mass_kg'],kg+30)
            self.assertEqual(d['lower_mass_kg'],{60:39,120:72}[kg])
            self.assertEqual(d['upper_mass_kg'],{60:51,120:78}[kg])
            self.assertEqual(d['input_sha256'],row['inputHash'])
            self.assertTrue(all(row['gates'].values()))
            self.assertFalse(d['old_motion_reused'])
        for shift in self.d['shifts']:
            key = shift['kg'],min(report.base.STEPS)
            old, = [r for r in self.ref['starts'] if (r['kg'],r['dt'])==key]
            self.assertEqual(shift,report.compare_starts(self.starts[key],old))
            self.assertLess(shift['maxTipShiftMm'],3.45)
            self.assertAlmostEqual(shift['maxEyeShiftMm'],{60:32.34,120:18.58}[key[0]],places=2)

    def test_block_inconsistent_starts(self):
        starts = self.d['starts']
        changed = dict(starts[0],ready=False)
        self.assertEqual(report.cases.eligible([changed]+starts[1:]),[kg for kg in [60,120] if kg!=changed['kg']])
        with self.assertRaises(ValueError):
            report.cases.eligible([dict(starts[0],startHash='other')]+starts[1:])
        with self.assertRaises(ValueError):
            report.cases.eligible(starts[:-1])

    def test_response(self):
        def index(data):
            return {(r['kg'],r['sign'],r['dt']):r for r in data['rows'] if r['mode']=='shared'}
        old,new = index(self.ref),index(self.d)
        self.assertEqual(len(self.d['rows']),12)
        self.assertEqual(set(new),set(product((60,120),(-1,0,1),report.base.STEPS)))
        for (kg,sign,dt),row in new.items():
            previous = old[kg,sign,dt]
            for k in ['inputHash','initialHash','startHash']:
                self.assertEqual(row[k],self.starts[kg,dt][k])
            self.assertEqual(row['prefix'],new[kg,0,dt]['prefix'])
            self.assertEqual(row['prefix']['count'],76)
            self.assertEqual(row['appliedImpulseNms'],previous['appliedImpulseNms'])
            self.assertTrue(row['executed'] and row['energyPass'])
            self.assertEqual(row['fault'],'NONE')
            self.assertEqual(row['passed'],not sign or kg==120)
            self.assertEqual(row['passed'],previous['passed'])
            if sign:
                self.assertGreater(row['peakRad'],previous['peakRad'])
                self.assertLess(row['peakRad'],.051)
                self.assertEqual(row['endS'],14 if kg==60 else 10.63)
            if sign and kg==60:
                self.assertFalse(row['missionChecks']['completed'])
                self.assertEqual(row['settling']['phase'],'BRAKE_HOLD')
                self.assertEqual(row['settling']['yaw']['maxGapS'],.72)
                self.assertEqual(row['settling']['spin']['maxGapS'],.70)
                comp = row['brakeComparison']
                self.assertAlmostEqual(comp['new']['firstFullS']-comp['old']['firstFullS'],.32)
                for key,peaks in [('old',[.0541,.0519,.0498]),('new',[.0443,.0429,.0396])]:
                    self.assertEqual([round(a,4) for a in comp[key]['peakVerticalRadPerS']],peaks)
        self.assertEqual(len(self.d['pairs']),6)
        for pair in self.d['pairs']:
            self.assertTrue(pair['full']['agreement'])
            self.assertEqual(pair['passed'],not pair['sign'] or pair['kg']==120)
            self.assertLess(pair['common']['tiltDifferenceRad'],.000016)
            self.assertLess(pair['common']['lineDifferenceN'],.79)


if __name__=='__main__':
    unittest.main()
