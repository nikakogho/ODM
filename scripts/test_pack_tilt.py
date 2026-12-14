from pathlib import Path
import json
import unittest
from scripts import segment_scope, pack_tilt as tilt, panel_follow as follow, follow_complete as full


class MotionSensitivity(unittest.TestCase):
    def read(self,module):
        name = Path(module.__file__).stem.replace('_','-')
        data = json.loads((tilt.ROOT/'project'/(name+'.json')).read_bytes())
        self.assertEqual(data['sources'],module.hashes())
        return data

    def test_union(self):
        rows = [[dict(pivot={'turns':{'pitch2':['Waist']}},trunk={}),dict(pivot={},trunk={})],
                [dict(pivot={},trunk={'turns':{'yaw2':['Waist','R back']}}),dict(pivot={},trunk={})]]
        n,records = tilt.joint(rows)
        self.assertEqual(n,2)
        self.assertEqual(len(records),1)
        self.assertEqual(records[0]['pitch2']|records[0]['yaw2'],{'Waist','R back'})
        self.assertNotIn('pitch2',tilt.joint(rows,'trunk')[1][0])

    def test_envelopes(self):
        data = self.read(tilt)
        original,alt = [data['survey'][k] for k in ('original','alternative')]
        self.assertEqual(original['turns']['either2']['any'],438)
        self.assertEqual(alt['turns']['either2']['any'],0)
        for row in [*data['survey'].values(),*(v for g in data['recorded'].values() for v in g.values())]:
            values = [row['shifts'][k]['thresholdMm'] for k in tilt.KEYS]
            self.assertEqual(values,sorted(values))
            for k in ('either2','either0.5'):
                self.assertLessEqual(row['turns'][k]['any'],row['shifts']['bound']['at11']['any'])
                self.assertLessEqual(row['turns'][k]['any'],sum(row['turns'][k]['byName'].values()))
        ledger = json.loads((tilt.ROOT/'project/pack-offset.json').read_bytes())
        for row in data['comparison'].values():
            for kg,v in row['standingRearMm'].items():
                self.assertAlmostEqual(row['firstMm']*ledger['standing'][kg]['fraction'],v,places=5)

    def test_reject_bad_transform(self):
        row = dict(delta=[None,None,None],turn={'rms':10},half={'rms':5},follow={'rms':0})
        with self.assertRaises(ValueError):
            follow.motion([row])
        row['delta'] = [0,0,10]
        self.assertEqual(follow.motion([row])['better'],1)
        row['delta'] = [0,0,8]
        with self.assertRaises(ValueError):
            follow.motion([row])

    def test_survey(self):
        data = self.read(follow)
        for label,group in data['survey'].items():
            for k,row in group.items():
                self.assertEqual(row['laterOnset'],0)
                self.assertEqual(row['cases']['16']['any'],0)
        self.assertEqual(data['survey']['original']['follow']['cases']['11']['any'],1)
        self.assertEqual(data['survey']['alternative']['follow']['cases']['11']['any'],0)

    def test_mass_scope(self):
        data = self.read(segment_scope)
        self.assertEqual(data,segment_scope.report())
        group = data['groups']['driveAndPowerKg']
        self.assertEqual([v['possibleByMass'] for v in group['cases']],[True,False,False])
        self.assertAlmostEqual(data['equipmentKg']*(1-group['maximumLowerFraction']),group['fixedUpperKg'])
        self.assertTrue(segment_scope.bound(100,60,.4)['possibleByMass'])
        self.assertIsNone(data['measuredSplit'])

    def test_complete(self):
        data = self.read(full)
        for n,groups in data['grids'].items():
            overall = groups['all']
            clips = [groups[k] for k in ('01_02','01_04')]
            self.assertEqual(overall['scores']['n'],102830)
            for key in ('n','outside5','better','worse'):
                self.assertEqual(overall['scores'][key],sum(v['scores'][key] for v in clips))
            for key in follow.KEYS:
                for mm,case in overall['overlap'][key]['cases'].items():
                    self.assertEqual(case['any'],sum(v['overlap'][key]['cases'][mm]['any'] for v in clips))
