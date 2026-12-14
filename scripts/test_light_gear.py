"""Regression checks for lighter virtual loads and the two 25 kg splits."""
from itertools import product
import unittest

import numpy as np

from scripts import light_gear as study


class Arithmetic(unittest.TestCase):
    def test_split_bounds_by_enumeration(self):
        for lower,upper,fixed_lower,fixed_upper,movable in product(range(4),repeat=5):
            total = fixed_lower+fixed_upper+movable
            allowed = [m for m in range(movable+1) if fixed_lower+m<=lower
                       and fixed_upper+movable-m<=upper]
            self.assertEqual(study.lower_interval(total,lower,upper,fixed_lower,movable),
                             [min(allowed),max(allowed)] if allowed else None)

    def test_distance_and_time_differ(self):
        d = dict(capstan_radius_m=.1,tail_tension_n=40.)
        v = np.array([-.1,0.,.001,.1,.3,0.])
        f = np.array([350.,350.,350.,240.,250.,350.])
        frames = [dict(tick=i,lines=dict(left=dict(output_rad_s=x/.1,tension_n=y)))
                  for i,(x,y) in enumerate(zip(v,f,strict=True))]
        raw = dict(inputs=dict(drive=d),frames=frames,dt_s=.02)
        cfg = dict(radiusM=.1,tailN=40.,thresholdMps=.001)
        r = study.demand(raw,dict(speed_left=v,left_n=f),cfg,'left')
        self.assertEqual(r['seconds'],.04)
        self.assertEqual(r['above20S'],.02)
        self.assertAlmostEqual(r['above20Fraction'],.75)
        self.assertAlmostEqual(r['travelMeanNm'],20.75)
        self.assertAlmostEqual(r['peakNm'],21.)


class Motion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.READ(study.OUTPUT)
        cls.prior = {(r['kg'],r['sign'],r['dt']):r for r in study.READ(study.prior.OUTPUT)['rows']}

    def test_allocations(self):
        self.assertEqual(self.data['sources'],study.sources())
        a = self.data['allocation']
        self.assertEqual(a,study.allocation())
        self.assertEqual(a['lowerExcessKg'],.39)
        self.assertEqual(a['lowerWithRollersKg'],6.19)
        self.assertEqual(a['upperWithRollersBelowKg'],18.81)
        for r in a['rows']:
            self.assertIsNone(r['lowerSupportWithAllLineBelowKg'])
            self.assertAlmostEqual(r['upperWithFrameKg']+r['unassignedKg'],18.81)
            self.assertAlmostEqual(r['lowerLineWithFrameUpperKg'][1],2.09)
            self.assertAlmostEqual(r['lowerLineWithFrameUpperKg'][0],2.09-r['unassignedKg'])

    def test_same_exposure_and_complete_contact(self):
        for key,plan in [('proportional',study.cases.PLAN),('allocated',study.allocated_cases.PLAN)]:
            d = self.data[key]
            self.assertEqual(d['plan'],plan)
            self.assertEqual(d['eligible'],[60,120])
            self.assertEqual(len(d['rows']),12)
            self.assertEqual(len(d['pairs']),6)
            self.assertEqual(len(d['starts']),4)
            starts = {(s['kg'],s['dt']):s for s in d['starts']}
            for s in starts.values():
                self.assertTrue(s['ready'])
                self.assertFalse(s['derived']['old_motion_reused'])
                self.assertAlmostEqual(s['derived']['lower_mass_kg'],.55*s['kg']+plan['lowerKg'])
                self.assertAlmostEqual(s['derived']['upper_mass_kg'],.45*s['kg']+plan['upperKg'])
            rows = {(r['kg'],r['sign'],r['dt']):r for r in d['rows']}
            self.assertEqual(set(rows),set(self.prior))
            for k,r in rows.items():
                person,sign,dt = k
                old = self.prior[k]
                self.assertEqual(old['framesHash'],r['previousFramesHash'])
                self.assertNotEqual(old['inputHash'],r['inputHash'])
                self.assertEqual(r['inputHash'],starts[person,dt]['inputHash'])
                self.assertEqual(old['appliedImpulseNms'],r['appliedImpulseNms'])
                self.assertEqual(r['points']['calls'],5*round(r['endS']/dt)+1)
                self.assertEqual(r['points']['missing'],[0]*4)
                self.assertGreater(min(r['points']['minimumN']),0)
                self.assertTrue(r['passed'] and r['continuous'] and r['energyPass'])
                check = r['resolution']
                self.assertEqual(check['abovePriorCheck'],r['yaw']['maxErrorNms']>=.003)
                self.assertEqual(check['abovePriorCheck'],person==120 and sign!=0)
                self.assertLessEqual(check['originalNms'],r['yaw']['maxErrorNms']+1e-10)
                if check['abovePriorCheck']:
                    audit = r['stages']
                    self.assertEqual(audit['framesHash'],r['framesHash'])
                    self.assertEqual(audit['sensorsHash'],r['sensorsHash'])
                    self.assertEqual(audit['stages'],4*round(r['endS']/dt))
                    self.assertEqual(audit['n'],r['yaw']['n'])
                    self.assertLess(audit['maxErrorNms'],1e-10)
                    self.assertLess(audit['loggedResidualNms'],1e-9)
                if sign:
                    self.assertLess(check['originalNms'],check['coarseNms'])
                    self.assertLess(check['originalNms'],check['simpsonNms'])
                else:
                    self.assertLess(r['yaw']['maxErrorNms'],1e-9)
                for side in ('left','right'):
                    a,b = [r['loads'][side][tag] for tag in ['before','after']]
                    self.assertLess(b['peakNm'],a['peakNm'])
                    self.assertLess(b['travelMeanNm'],a['travelMeanNm'])
                    self.assertLess(b['lowNm'],b['travelMeanNm'])
                    self.assertLess(b['travelMeanNm'],b['peakNm'])
                    self.assertEqual(a['above20Fraction'],float(person==120))
                    if person==60:
                        self.assertEqual(b['above20S'],0)
                    else:
                        self.assertGreater(b['travelMeanNm'],20)
                        self.assertGreater(b['above20Fraction'],.8)
                    fine = rows[person,sign,.00025]['loads'][side]['after']
                    self.assertLess(abs(fine['peakNm']-b['peakNm']),.01)
                    self.assertLess(abs(fine['above20Fraction']-b['above20Fraction']),.002)
            for p in d['pairs']:
                self.assertTrue(p['passed'] and p['continuous'] and p['full']['agreement'])
