"""Exercise paired drawing identities without private survey records."""
from hashlib import sha256
import json
from pathlib import Path
import unittest

from scripts import nine_holdout_stance as study

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT / f'project/nine-{name}.json').read_bytes())


class HoldoutStance(unittest.TestCase):
    def test_identity_across_cases(self):
        yes,late,never = (60,2.5,3.),(73.2,-1.2,.3),(None,-5.,-2.)
        # Drawing 1 loses balance despite being clear. Drawing 3 gains
        # balance on the old mask. Drawing 4 newly clears storage.
        scores = dict(original=[yes,yes,never,late,yes]+[late]*123,
                      trimmed=[yes,late,never,yes,yes]+[late]*123)
        storage = dict(original={0,1,2,3},trimmed={0,1,2,3,4})
        result = study.combine(storage,scores)
        self.assertEqual((result['retained'],result['lost'],result['gained']),(1,1,2))
        old,new = result['rows']
        self.assertEqual((old['matched']['pass60'],new['matched']['pass60']),(2,3))
        self.assertEqual((old['missStorage'],new['missStorage']),(124,123))
        for r in old,new:
            self.assertEqual(r['missStanding'],2)
            m = r['matched']
            self.assertIsNone(m['minimumKg'])
            self.assertEqual(m['pairedPass'],m['drawings']-1)
            self.assertEqual((m['worst60Mm'],m['worstPairedMm']),(-5.,-2.))
        storage = dict.fromkeys(scores,{0,1,3})
        result = study.combine(storage,scores)
        self.assertEqual((result['retained'],result['lost'],result['gained']),(1,1,1))
        for r in result['rows']:
            self.assertEqual(r['matched']['minimumKg'],73.2)

    def test_holdout_controls(self):
        data = read('holdout-stance')
        controls = read('trim-stance')
        source, = [r for r in read('trim-holdout')['rows'] if r['pose']=='all']
        for key in ('gearKg','addedKg'):
            self.assertEqual(data[key],controls[key])
        self.assertEqual([r['case'] for r in data['rows']],['original','trimmed'])
        for r,count in zip(data['rows'],('lost','gained'),strict=True):
            full,m = r['all128'],r['matched']
            self.assertEqual(m['drawings'],source[r['case']]['clear'])
            self.assertEqual(full['drawings'],128)
            self.assertEqual(full['drawings']-m['drawings'],r['missStorage'])
            self.assertEqual(m['drawings']-m['pass60'],r['missStanding'])
            self.assertEqual(m['pass60'],data['retained']+data[count])
            for key in ('pass60','pairedPass'):
                self.assertTrue(0<=full[key]-m[key]<=r['missStorage'])
            for key in ('worst60Mm','worstPairedMm'):
                self.assertLessEqual(full[key],m[key])
            for c in full,m:
                self.assertTrue(c['pass60']<=c['pairedPass']<=c['drawings'])
                self.assertEqual(c['pass60']==c['drawings'],c['minimumKg']==60)
                self.assertEqual(c['pairedPass']==c['drawings'],c['worstPairedMm']>1e-8)
        self.assertLessEqual(data['retained'],source['paired']['bothClear'])
        for k in ('baseline','physicalFit','actualPacking','adjustmentVerified','loadedMotion'):
            self.assertIsNone(data[k])
        self.assertIn('project/nine-trim-holdout.json',data['sources'])
        for path,pin in data['sources'].items():
            self.assertEqual(pin,sha256((ROOT/path).read_bytes()).hexdigest(),path)
