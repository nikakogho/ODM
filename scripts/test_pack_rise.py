import json
import unittest
from scripts import pack_rise as rise, pack_challenge, pack_adjustment, pack_rear


class VerticalTest(unittest.TestCase):
    def test_open_interval(self):
        rows = [['L thigh',-10,72.1],['R thigh band',-1,61],['L yoke',72.1,400]]
        self.assertEqual(rise.minimum(rows),72.1)
        self.assertEqual(rise.names(rows,72.1),set())
        self.assertEqual(rise.names(rows,72),{'L thigh'})
        self.assertEqual(rise.names(rows,73),{'L yoke'})
        self.assertEqual(rise.minimum([]),0)
        for bad in [[['Pelvis',10,56]],[['Pelvis',-1,200]],[['Waist',1,float('nan')]]]:
            with self.assertRaises(ValueError):
                rise.minimum(bad)

    def test_first_position(self):
        first = pack_adjustment.first
        self.assertEqual(first([['a',-1,1],['b',1,300]]),1)
        self.assertIsNone(first([['b',.8,150],['a',-1,1]]))
        self.assertEqual(first([['c',5,8],['b',1,4],['a',-10,2]]),4)
        self.assertEqual(first([['a',3,200]]),0)

    def test_survey_replay(self):
        study = json.loads((rise.ROOT/'project/pack-challenge.json').read_bytes())
        self.assertEqual(study['sources'],pack_challenge.hashes())
        self.assertEqual(len(study['examples']),13)
        self.assertEqual(sum(v['replayMm']>v['representativeMm'] for v in study['examples'].values()),12)
        self.assertEqual(study['cases']['127']['joint']['lower'],41)
        self.assertEqual(study['cases']['127']['earlier']['lower'],0)
        data = json.loads((rise.ROOT/'project/pack-adjustment.json').read_bytes())
        self.assertEqual(data['sources'],pack_adjustment.hashes())
        for v in data['estimates'].values():
            self.assertEqual(v['solved']+v['noSharedHeight'],5428)
            self.assertEqual(v['atHighest']['any']-v['regained'],v['noSharedHeight'])
            self.assertEqual(sum(v['choicesNeeded'].values()),v['solved'])
            self.assertGreater(v['below'],0)
            self.assertEqual(v['atFirst']['lower'],0)
            self.assertEqual(sum(row['noSharedHeight'] for row in v['bands']),v['noSharedHeight'])
            self.assertLessEqual(v['alwaysOnePair'],v['noSharedHeight'])

    def test_rear_sweep(self):
        study = json.loads((rise.ROOT/'project/pack-rear.json').read_bytes())
        self.assertEqual(study['sources'],pack_rear.hashes())
        rows = list(study['survey'].values())+[r for g in study['recorded'].values() for r in g.values()]
        for row in rows:
            counts = [v['any'] for v in row['cases'].values()]
            self.assertEqual(counts,sorted(counts,reverse=True))
            self.assertEqual(row['cases'][str(row['firstMm'])]['any'],0)
            if row['firstMm']:
                self.assertGreater(row['cases'][str(row['firstMm']-1)]['any'],0)
        self.assertEqual(max(v['firstMm'] for v in rows),study['firstMm'])
        with self.assertRaises(ValueError):
            pack_rear.sweep([[['Waist',1,2]]])

    def test_totals(self):
        result = json.loads((rise.ROOT/'project/pack-rise.json').read_bytes())
        self.assertEqual(result['sources'],rise.hashes())
        chosen = result['firstMm']
        for n,groups in result['grids'].items():
            self.assertEqual(set(groups),{'recorded',*rise.run.SURVEY})
            for pose,rows in groups.items():
                for mode,summary in rows.items():
                    self.assertLessEqual(summary['thresholdMm'],chosen)
                    self.assertEqual(summary['cases'][str(chosen)]['lower'],0)
                    for item in summary['cases'].values():
                        self.assertLessEqual(item['lower'],item['any'])
                        self.assertLessEqual(item['any'],sum(item['byName'].values()))
        self.assertTrue(any(row['cases'][str(chosen-1)]['lower'] for groups in result['grids'].values()
                            for poses in groups.values() for row in poses.values()))
