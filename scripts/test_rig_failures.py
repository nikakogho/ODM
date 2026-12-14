"""Offline consistency checks on the aggregate failure breakdown."""
import json
import unittest

from scripts import rig_failures as study


class FailureBreakdown(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((study.ROOT/'project/rig-failures.json').read_bytes())
        cls.old = json.loads(study.REFERENCE.read_bytes())

    def test_reference(self):
        prior = self.old['overall']
        result = self.data['primary']
        self.assertEqual(result['n'],8606)
        for key in ('n','body','self','other','degenerate'):
            self.assertEqual(prior[key], result[key])
        self.assertEqual(result['either'],prior['bodyOrSelf'])
        self.assertEqual(result['both'],prior['bodyAndSelf'])
        for name,v in result['panels'].items():
            for key in ('body','self'):
                self.assertEqual(v[key],prior['regions'][name][key])
            self.assertGreaterEqual(sum(v['targets'].values()),v['body'])
            self.assertTrue(all(0<n<=v['body'] for n in v['targets'].values()))
        for hip in study.HIPS:
            self.assertEqual(result['panels'][hip],self.data['hips']['48']['panels'][hip])

    def test_paired_counts(self):
        hips = self.data['hips']
        self.assertEqual(set(hips),{'0','12','48','96'})
        for n,total in hips.items():
            by_clip = [cases[n] for cases in self.data['hipsByClip'].values()]
            for key in ('n','body','self','either','both','other','degenerate'):
                self.assertEqual(total[key],sum(s[key] for s in by_clip))
            self.assertEqual(total['either'],total['body']+total['self']-total['both'])
            pair = total['vs48']
            self.assertEqual(pair['retained']+pair['resolved'],hips['48']['either'])
            self.assertEqual(pair['retained']+pair['added'],total['either'])
            for key in ('retained','resolved','added'):
                self.assertEqual(pair[key],sum(s['vs48'][key] for s in by_clip))
            for name in study.HIPS:
                for part,count in total['panels'][name]['targets'].items():
                    self.assertEqual(count,sum(s['panels'][name]['targets'].get(part,0) for s in by_clip))

    def test_location_and_steps(self):
        primary = self.data['primary']['panels']
        self.assertEqual(self.data['front']['body'],167)
        for side in ('L','R'):
            front = primary[side+' front']
            self.assertEqual(front['targets'],{'Trunk':front['body']})
        self.assertEqual(primary['L hip']['targets'],{'L hand':44,'L thumb':28,'L forearm':37})
        self.assertEqual(primary['R hip']['targets'],{'R thigh':12,'R forearm':2,'Pelvis':3})
        hips = self.data['hips']
        for n,b,f in [(0,40,0),(12,41,0),(48,60,65),(96,62,71)]:
            row = hips[str(n)]
            self.assertEqual((row['body'],row['self'],row['both'],row['panels']['L hip']['self']),
                             (b,f,0,f))
        self.assertEqual(hips['12']['vs48'],dict(retained=41,resolved=84,added=0))
        self.assertGreater(hips['12']['maxHipElongation'],hips['48']['maxHipElongation'])
        self.assertGreater(hips['12']['maxHipShortening'],hips['48']['maxHipShortening'])

    def test_multiple_contacts_and_repeat_counting(self):
        def scene(*names, fold=False):
            return dict(body=list(names),targets={n:['Trunk','L thigh'] for n in names},
                        self=['L hip'] if fold else [],other=[],degenerate=[])
        base = [scene('L hip','R hip'),scene('L front'),scene(fold=True)]
        other = [scene(),scene('R hip'),scene('L hip',fold=True)]
        result = study.counts(other,study.HIPS)
        self.assertEqual((result['body'],result['self'],result['both'],result['either']),(2,1,1,2))
        self.assertEqual(result['panels']['L hip']['targets'],{'L thigh':1,'Trunk':1})
        self.assertEqual(study.paired(base,other),dict(retained=1,resolved=1,added=1))


if __name__=='__main__':
    unittest.main()
