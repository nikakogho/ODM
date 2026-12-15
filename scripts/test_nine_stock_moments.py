"""Independent offline controls for removing virtual stock from the lower body."""
from itertools import product
from math import cos, sin
import unittest

import numpy as np
from scipy.optimize import bisect

from scripts import nine_stock_moments as study


def key(r):
    return r['shape'],r['kg'],r['stepMs']


class Synthetic(unittest.TestCase):
    def test_point_at_centre_and_invalid_removals(self):
        center = np.array([0.,.25,-.002])
        body = dict(lowerKg=40.,lowerCentre=center,lowerInertia=[3.,5.,5.])
        mass,new,inertia = study.subtract(body,center,4.1)
        self.assertAlmostEqual(mass,35.9)
        np.testing.assert_array_equal(new,center)
        np.testing.assert_array_equal(inertia,body['lowerInertia'])
        for invalid in (-.01,4.11,float('nan')):
            with self.assertRaises(ValueError):
                study.subtract(body,center,invalid)
        with self.assertRaises(ValueError):
            study.subtract(body,np.array([0.,2.,0.]),4.1)


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.rows = cls.data['rows']
        cls.models = {(c['profile'],c['model']['kg']):c['model']
                      for c in study.read('project/posture-path.json')['cases']}
        cls.motion = {}
        for name in ('row-motion','row-heavy-motion','mid','tall-motion'):
            doc = study.read('project/nine-'+name+'.json')
            for r in doc['rows']:
                if r['case']=='revised':
                    k = doc['shape'],r.get('kg',doc.get('kg')),1000*r['dt']
                    cls.motion[k] = r

    def test_original_runs_and_stops_preserved(self):
        self.assertEqual(self.data['sources'],study.sources())
        for field in ('loadedMotion','physicalFit','requiredInventoryM'):
            self.assertIsNone(self.data[field])
        inventory = study.read('project/nine-inventory-runs.json')
        source = {key(r):r for r in inventory['rows']}
        pairs = [('short',60),('short',120),('tall',60),('tall',90),('tall',120)]
        self.assertCountEqual(map(key,self.rows),[(*p,dt) for p,dt in product(pairs,(.25,.5))])
        self.assertCountEqual(map(key,self.rows),source.keys())
        for r in self.rows:
            old = source[key(r)]
            run = self.motion[key(r)]
            for field in ('stop','endS','rawHash','boundedThroughS'):
                self.assertEqual(r[field],old[field])
            self.assertEqual(r['rawHash'],run['rawHash'])
            failed = (r['shape'],r['kg'])==('tall',120)
            self.assertEqual(r['stop'],'No unique final equilibrium' if failed else None)
            self.assertEqual(r['endS'],22 if failed else 24)
            self.assertEqual(r['original']['gearKg'],old['gearKg'])
            for field in ('totalKg','upperKg','lowerKg'):
                self.assertAlmostEqual(r['original'][field],run['body'][field],places=10)
            for field in ('upperCentre','lowerCentre','upperInertia','lowerInertia'):
                self.assertEqual(r['original'][field],run['body'][field])

    def test_one_removal_at_pre_frame_centre(self):
        line = study.read('project/system-inputs.json')['line']
        inventory = study.read('project/line-inventory.json')['inventory']
        removed = (inventory['availableM']-10)*line['gramsPerMetre']/1000
        self.assertAlmostEqual(removed,3.28)
        self.assertAlmostEqual(self.data['removedKg'],removed)
        ledger = study.read('project/nine-ledger.json')
        lower = {(v['shape'],v['kg']):v['lowerKg'] for v in ledger['frames']}
        for r in self.rows:
            idx = r['shape'],r['kg']
            point = (0.,*self.models[idx]['lower'])
            old,new = r['original'],r['lighter']
            for b in (old,new):
                self.assertAlmostEqual(b['totalKg'],r['kg']+b['gearKg'])
                self.assertAlmostEqual(b['totalKg'],b['upperKg']+b['lowerKg'])
            self.assertAlmostEqual(old['lowerKg'],.55*r['kg']+lower[idx])
            for field in ('gearKg','totalKg','lowerKg'):
                self.assertAlmostEqual(old[field]-new[field],removed,places=10)
            for field in ('upperKg','upperCentre','upperInertia','yKgM','zKgM'):
                self.assertEqual(new[field],old[field])

            # Reassemble the old body around its original centre. This
            # independently checks the signs and all three diagonal axes.
            a,b = old['lowerCentre'],new['lowerCentre']
            for axis in range(3):
                self.assertAlmostEqual(new['lowerKg']*b[axis]+removed*point[axis],
                                       old['lowerKg']*a[axis],places=10)
                inertia = new['lowerInertia'][axis]
                self.assertGreater(inertia,0)
                for j in range(3):
                    if j!=axis:
                        inertia += new['lowerKg']*(b[j]-a[j])**2 + removed*(point[j]-a[j])**2
                self.assertAlmostEqual(inertia,old['lowerInertia'][axis],places=10)

    def test_drawing_specific_support_and_pitch(self):
        heights = {r['id']:r['stature'] for r in study.read('project/rig-profiles.json')['profiles']}
        prior = study.read('project/nine-reserve-moment.json')
        baseline = {(r['shape'],r['kg']):f['beforeMm'] for r in prior['rows']
                    if r['pack']=='nominal' for f in r['frames']
                    if (f['frameShape'],f['frameKg'])==(r['shape'],r['kg'])}
        for r in self.rows:
            idx = r['shape'],r['kg']
            m = self.models[idx]
            flat = m['flat']
            heel,front = [v[1] for v in m['sole']]
            self.assertAlmostEqual(-1000*heel,25*heights[r['shape']]/640)
            self.assertAlmostEqual(1000*front,55*heights[r['shape']]/640)
            self.assertAlmostEqual(r['original']['heelMm'],baseline[idx],places=8)
            angles = []
            for b in (r['original'],r['lighter']):
                _,y,z = b['lowerCentre']
                low = -b['lowerKg']*(y*sin(flat)+z*cos(flat))
                self.assertAlmostEqual(b['lowerKgM'],low,places=10)
                _,y,z = b['upperCentre']
                self.assertAlmostEqual(b['yKgM'],b['upperKg']*y,places=10)
                self.assertAlmostEqual(b['zKgM'],b['upperKg']*z,places=10)
                support = heel + b['heelMm']/1000
                self.assertAlmostEqual(support,front-b['frontMm']/1000,places=10)
                # Invert the reported offset, then verify both segment
                # moments imply the same pitch under the archived spring.
                upper = support*b['totalKg']-low
                angle = flat + upper*m['gravity']/m['spring']
                self.assertLess(abs(angle-flat),m['limit'])
                self.assertAlmostEqual(upper,b['upperKg']*(y*sin(angle)+z*cos(angle)),places=9)
                angles.append(angle)
            self.assertAlmostEqual(*angles,places=10)

    def test_torso_bounds_against_independent_pitch_roots(self):
        field = study.read('project/nine-sweep-map.json')
        origins = {r['shape']:r['originMm'] for r in field['rows']}
        step = field['stepMm']
        for r in self.rows:
            m = self.models[r['shape'],r['kg']]
            b = r['lighter']
            bounds = r['torsoBounds']
            self.assertTrue(bounds['clear'])
            self.assertGreater(min(bounds['heelBoundMm'],bounds['frontBoundMm']),0)
            _,yc,zc = origins[r['shape']]
            flat = m['flat']
            leg = m['lower'][0]*sin(flat)+m['lower'][1]*cos(flat)
            rear,front = [v[1] for v in m['sole']]
            # Include centre and extremes at zero, half and full transfer.
            for mass,y,z in product((0.,.41,.82),(yc-6*step,yc,yc+6*step),(zc,zc+4*step,zc+8*step)):
                low = b['lowerKgM']+mass*leg
                Y = b['yKgM']+mass*y/1000
                Z = b['zKgM']+mass*z/1000

                def residual(a):
                    return m['gravity']*(Y*sin(a)+Z*cos(a))-m['spring']*(a-flat)

                a = bisect(residual,flat-m['limit'],flat+m['limit'])
                support = (low+Y*sin(a)+Z*cos(a))/b['totalKg']
                self.assertGreater(1000*(support-rear),bounds['heelBoundMm'])
                self.assertGreater(1000*(front-support),bounds['frontBoundMm'])


if __name__=='__main__':
    unittest.main()
