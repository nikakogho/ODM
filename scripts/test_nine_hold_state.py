"""Compare recovered coordinates with archived results without running the solver."""
from hashlib import sha256
from itertools import product
import json
from math import cos, isfinite, sin
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT / f'project/nine-{name}.json').read_bytes())


class HoldState(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read('hold-state')
        cls.archive = {(r['shape'],r['dt']):r for r in read('region-motion')['rows']}

    def test_routes_and_hashes(self):
        rows = self.data['rows']
        self.assertCountEqual([(r['shape'],r['dt']) for r in rows],
                              product(('short','tall'),(.00025,.0005)))
        for r in rows:
            run = self.archive[r['shape'],r['dt']]
            trial = run['trial']
            self.assertEqual(r['kg'],{'short':60,'tall':120}[r['shape']])
            self.assertEqual(r['kg'],trial['kg'])
            self.assertNotEqual(r['rawHash'],run['controlHash'])
            self.assertEqual(r['rawHash'],trial['rawHash'])
            for k in ('rawHash','floorHash'):
                self.assertEqual(r[k],trial['landing'][k])
        self.assertIn('project/nine-region-motion.json',self.data['sources'])
        for path,pin in self.data['sources'].items():
            self.assertEqual(pin,sha256((ROOT/path).read_bytes()).hexdigest(),path)
        for key in ('physicalFit','lateralState'):
            self.assertIsNone(self.data[key])

    def test_reconstructed_hold(self):
        reference = read('twist-hold')['rows']
        for r in self.data['rows']:
            f, = [v['frozen'] for v in reference if (v['kg'],v['dt'])==(r['kg'],r['dt'])]
            for key in ('rawHash','floorHash'):
                self.assertEqual(r[key],f[key])
            top = r['samples']['top']
            for key in ('paidM','wallN','pullN'):
                self.assertEqual(top[key],f[key])
            lower,upper = top['q'][2:]
            low_error,high_error = r['pitchErrorRad']
            self.assertAlmostEqual(low_error,lower-f['lowerRad'],places=14)
            self.assertAlmostEqual(high_error-low_error,(upper-lower)-f['jointDeltaRad'],places=14)
            self.assertLess(max(abs(low_error),abs(high_error)),1e-8)

    def test_archived_events(self):
        for r in self.data['rows']:
            dt = r['dt']
            trial = self.archive[r['shape'],dt]['trial']
            landing = trial['landing']
            samples = r['samples']
            self.assertEqual(set(samples),{'start','top','contact','transfer','end'})
            for key,t in [('start',0),('top',12),('contact',trial['summary']['firstS']),('end',24)]:
                self.assertEqual(samples[key]['tick'],round(t/dt))
            self.assertEqual(samples['start']['floorN'],trial['events'][0]['loadN'])
            self.assertEqual(samples['top']['floorN'],0)
            self.assertEqual(samples['contact']['tick'],landing['firstTick'])
            self.assertEqual(samples['contact']['floorN'],landing['floorN'][0])
            for key in ('contact','end'):
                s = samples[key]
                snap, = [v for v in landing['snapshots'] if v['tick']==s['tick']]
                for name in ('floorN','wallN','pullN','paidM'):
                    self.assertEqual(s[name],snap[name])
            transfer = samples['transfer']
            window = landing['support'][0]
            self.assertTrue(round(22/dt)<=transfer['tick']<round(23/dt))
            self.assertEqual(transfer['wallN'],window['minWallN'])
            self.assertEqual(transfer['wallN']==0,window['zeroWallMs']>0)

    def test_rotated_centres(self):
        for r in self.data['rows']:
            trial = self.archive[r['shape'],r['dt']]['trial']
            body = trial['body']
            lo,hi = trial['paidRangeM']
            for key,s in r['samples'].items():
                for attr in ('q','v','acceleration'):
                    self.assertEqual(len(s[attr]),4)
                    self.assertTrue(all(map(isfinite,s[attr])))
                self.assertTrue(lo<=s['paidM']<=hi)
                self.assertTrue(0<=s['weakN']<=s['wallN']+1e-10)
                # Angles are absolute. The lower vector goes from its centre
                # to the joint, the upper from the joint to its centre.
                lower,_,a,b = s['q']
                _,ly,lz = body['lowerCentre']
                _,uy,uz = body['upperCentre']
                joint = lower + ly*cos(a)-lz*sin(a)
                upper = joint + uy*cos(b)-uz*sin(b)
                moment = lower*body['lowerKg']+upper*body['upperKg']
                self.assertAlmostEqual(s['comY'],moment/(r['kg']+trial['gearKg']),places=12,msg=key)

    def test_first_contact_rate(self):
        cases = json.loads((ROOT/'project/posture-path.json').read_bytes())['cases']
        for r in self.data['rows']:
            trial = self.archive[r['shape'],r['dt']]['trial']
            model, = [c['model'] for c in cases if (c['kg'],c['profile'])==(r['kg'],r['shape'])]
            s = r['samples']['contact']
            obs = trial['summary']['landing']['first']
            _,ly,lz = trial['body']['lowerCentre']
            sy,sz = model['sole'][['rear','front'].index(obs['edge'])]
            a = s['q'][2]
            b = a-model['flat']
            arm = ly*sin(a)+lz*cos(a)+sy*sin(b)+sz*cos(b)
            y = s['q'][0]+ly*cos(a)-lz*sin(a)+sy*cos(b)-sz*sin(b)
            self.assertAlmostEqual(s['v'][0]-s['v'][2]*arm,obs['verticalMps'],places=11)
            self.assertAlmostEqual(1000*y,obs['gapMm'],places=8)
