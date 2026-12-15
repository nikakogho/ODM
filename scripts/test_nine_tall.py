"""Check the tall model independently against the archived mass and frame transfer."""
from functools import lru_cache
from itertools import product
import json
from math import fsum
from pathlib import Path
import unittest
from unittest.mock import patch

import numpy as np

from scripts import nine_expand_cases as original, nine_tall as static, nine_tall_motion as motion


@lru_cache(maxsize=2)
def transfer(kg):
    return original.transfer(kg,'tall')


def loaded(base,ref):
    return static.model.load.Loaded(**dict(vars(base), upper=tuple(ref['upper']),
                                           upperMass=ref['upperKg'],gearKg=ref['gearKg']))


def moments(cfg, base, revised):
    """Evaluate all signed changes directly about the final upper centre."""
    points = []
    # The archive's five moving boxes. The tall drawing places their reference
    # plane 160 mm behind the joint, 5 mm farther than in the short comparison.
    for box in static.read('project/nine-boxes.json')['layouts']['flat']['items']:
        key = box['key']
        if key not in ('drive','power','brake'):
            continue
        x,y,z = box['centre']
        prior = {'drive':1.42,'power':2.5,'brake':3.5}[key]
        mass = {'drive':1.42,'power':3.2*.45359237,'brake':4.28}[key]
        points.append((-prior,(x/1000,y/1000,(z-160)/1000)))
        if revised:
            y += -155.4 if key=='brake' else 153.
            z += 10.
        points.append((mass,(x/1000,y/1000,(z-160)/1000)))
    points.append((base.upperMass,(0.,*base.upper)))
    total = fsum(m for m,_ in points)
    centre = [fsum(m*p[i] for m,p in points)/total for i in range(3)]
    # Translation about each axis involves only the other two coordinates.
    radii = cfg['body']['upper_radius_gyration_m']
    inertia = [base.upperMass*radii[i]**2 +
               fsum(m*(p[j]-centre[j])**2 for m,p in points for j in range(3) if i!=j)
               for i in range(3)]
    return total, centre, inertia


class TallStatic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = static.read(static.OUTPUT)
        cls.rows = {(r['kg'],r['case']):r for r in cls.data['rows']}

    def test_archive(self):
        self.assertEqual(self.data['sources'], static.sources())
        self.assertEqual(self.data['shape'], 'tall')
        for key in ('loadedMotion','rangeValidated','pricedDrive','physicalFit'):
            self.assertIsNone(self.data[key])
        self.assertEqual(len(self.data['rows']), 4)
        self.assertCountEqual(self.rows, product((60,120), ('control','revised')))
        archived = {r['kg']:r for r in static.read('project/nine-pack.json')['rows']
                    if r['shape']=='tall' and r['pairKg']==8.56}
        for kg in (60,120):
            r = self.rows[kg,'control']
            for key in ('upperKg','lowerKg','heelMm','gearKg'):
                self.assertAlmostEqual(r[key], archived[kg][key])
            self.assertEqual(r['upper'], archived[kg]['upper'])
            self.assertAlmostEqual(r['gearKg'], 30+1.56+3.2*.45359237-2.5)

    def test_signed_moments_at_tall_plane(self):
        for kg in (60,120):
            cfg, base, _, _ = transfer(kg)
            for case in ('control','revised'):
                r = self.rows[kg,case]
                revised = case=='revised'
                self.assertEqual((r['planeMm'],r['order'],r['stepMm']),
                                 (160,'LBD',10) if revised else (160,'LDB',0))
                total, centre, inertia = moments(cfg,base,revised)
                self.assertAlmostEqual(r['upperKg'], total)
                self.assertAlmostEqual(r['lowerKg'], kg+30-base.upperMass)
                self.assertAlmostEqual(total+r['lowerKg'], kg+r['gearKg'])
                for x,y in zip(centre,[0.,*r['upper']],strict=True):
                    self.assertAlmostEqual(x,y,places=11)
                for x,y in zip(inertia,r['upperInertia'],strict=True):
                    self.assertAlmostEqual(x,y,places=10)

    def test_sole_adapter_and_outbound_exception(self):
        model = static.model
        preload = model.frame.depth.prior
        floor = preload.p.pitch.floor
        original_shapes = floor.shapes
        soles = original_shapes()
        tall = np.array(soles['tall']['dense'])/1000
        short = np.array(soles['short']['dense'])/1000
        self.assertGreater(np.ptp(tall[:,:,2]),np.ptp(short[:,:,2]))
        cfg,base,tips,_ = transfer(120)
        ref = self.rows[120,'revised']
        m = loaded(base,ref)
        # Recreate the last outbound reading without the reversal or its foot position.
        path = list(model.drive.slip.solve(m,.3,200))
        q = path[199]
        self.assertFalse(q['direction'])
        self.assertLess(abs(q['horizontal']), .3*q['ground'])
        paid, pull = model.line(cfg,m,q,.995)
        reading = dict(paidMm=paid*1000,pullN=pull,loadN=q['ground'],mode='stick')
        original.target('pitch',m,cfg,reading)
        self.assertAlmostEqual(reading['estimateMm'],ref['outbound']['finalEstimateMm'])
        self.assertAlmostEqual(reading['usedM'],model.drive.slip.location(m,q),places=10)
        self.assertNotAlmostEqual(reading['estimateMm'],ref['reverse']['finalEstimateMm'])
        with static.profile(120):
            with patch.object(preload.p,'validate',wraps=preload.p.validate) as check:
                preload.validate(model.load.reference(),cfg,m,tips,q,.995)
                np.testing.assert_array_equal(check.call_args.args[3],tall)
        self.assertIs(floor.shapes,original_shapes)
        self.assertEqual((model.KG,model.SHAPE,model.PLANE,model.motion.PLANE),
                         (120,'short',155,155))

    def test_static_gates(self):
        for case,r in self.rows.items():
            self.assertEqual(r['outbound']['stationary'],case==(120,'revised'))
            self.assertIsNone(r['stop'])
            for key in ('start','full','outbound','reverse'):
                sample = r[key]
                if sample is None:
                    self.assertTrue(r['stop'])
                    continue
                self.assertLess(max(sample['linear'],sample['angular']),1e-6)
                if key=='start':
                    self.assertEqual(sample['mode'],'flat')
                    continue
                self.assertAlmostEqual(sample['loadN'], (1-sample['lineShare'])*
                                       (r['kg']+r['gearKg'])*9.80665)
                if not sample['stationary']:
                    self.assertEqual(sample['targetStop'],'No stationary contact')
                    self.assertIsNone(sample['finalEstimateMm'])
                else:
                    self.assertEqual(sample['mode'],'stick')
                    self.assertIsNone(sample['targetStop'])
                    self.assertGreater(sample['wallN'],0)
                    for check in sample['pitch']:
                        self.assertTrue(check['uniqueWithWall'])
                        self.assertEqual(check['feasible'],1)
                        self.assertLess(abs(check['positionErrorMm'][0]),1e-7)
            back = r['reverse']
            if back:
                self.assertEqual(back['lineShare'],.995)
                self.assertEqual(r['stop'],back['targetStop'])
                self.assertAlmostEqual(r['referenceM']*1000,back['paidMm'])
                if not r['stop']:
                    self.assertTrue(back['stationary'])
                    self.assertIsNotNone(back['finalEstimateMm'])


class TallMotion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = motion.read(motion.OUTPUT)
        cls.rows = cls.data['rows']
        cls.reference = {r['kg']:r for r in static.read(static.OUTPUT)['rows']
                         if r['case']=='revised' and not r['stop']}

    def test_only_admitted_revised_models(self):
        self.assertEqual(self.data['sources'], motion.sources())
        self.assertEqual(self.data['shape'], 'tall')
        self.assertEqual(self.data['failedStarts'],[])
        for key in ('physicalFit','rangeValidated','pricedDrive'):
            self.assertIsNone(self.data[key])
        self.assertCountEqual([(r['kg'],r['dt']) for r in self.rows],
                              product(self.reference,(.00025,.0005)))
        for r in self.rows:
            ref = self.reference[r['kg']]
            for key in ('case','order','stepMm','planeMm','gearKg','matchM','referenceM'):
                self.assertEqual(r[key], ref[key])
            b = r['body']
            self.assertEqual((b['capacityAh'],b['ratio']), (9,16))
            self.assertEqual(b['upperCentre'],[0.,*ref['upper']])
            self.assertAlmostEqual(b['movingKg'], r['kg']+r['gearKg'])
            self.assertEqual(b['totalKg'], b['movingKg'])
            self.assertAlmostEqual(b['upperKg'], ref['upperKg'])
            self.assertAlmostEqual(b['lowerKg'], ref['lowerKg'])
            for a,z in zip(b['upperInertia'],ref['upperInertia'],strict=True):
                self.assertAlmostEqual(a,z,places=10)
            self.assertAlmostEqual(r['events'][0]['loadN'],ref['start']['loadN'],places=5)

    def test_early_stop_excludes_return(self):
        # A stopped ascent can still have sampled heights and a valid body.
        r = self.rows[0]
        ref = self.reference[r['kg']]
        data = {k:r[k] for k in ('case','order','stepMm','planeMm','body','dt','target')}
        partial = dict(kg=r['kg'],profile='tall',gearKg=r['gearKg'],stop='clipping',end=.5,
                       trace=[dict(s=0.)],stats=dict(maxRiseMm=1.))
        record = {k:r[k] for k in ('case','dt','gearKg','matchM','referenceM')}
        record.update(method='pitch',job=[r['kg'],'tall',r['dt'],1.9],trip=None,
                      observed={},events=r['events'][:1],
                      ascentHash=motion.previous.recovery.digest(partial['trace']))
        data.update(ascent=partial,result=record)
        with patch.object(motion.cases,'filename') as source:
            source.return_value.read_bytes.return_value = json.dumps(data).encode()
            stopped = motion.row(Path(),ref,r['dt'])
            s = stopped['summary']
            self.assertEqual((s['stage'],s['stop'],s['riseMm']),('ascent','clipping',1.))
            self.assertIsNone(stopped['positionCheck'])
            for k in ('freeMs','firstS','landing','finalPercent'):
                self.assertIsNone(s[k])
            for k in ('stats','traceHash','packJ'):
                self.assertIsNone(stopped[k])
            record['observed'] = dict(mode='stick')
            source.return_value.read_bytes.return_value = json.dumps(data).encode()
            with self.assertRaisesRegex(ValueError,'Return after stopped ascent'):
                motion.row(Path(),ref,r['dt'])

    def test_final_pose_with_known_location(self):
        for r in self.rows:
            kg, reading, check = r['kg'], r['reading'], r['positionCheck']
            self.assertTrue(505<r['ascentRiseMm']<512)
            self.assertEqual(reading['mode'],'stick')
            self.assertGreater(reading['loadN'],0)
            self.assertAlmostEqual(r['summary']['positionErrorMm'],
                                   (reading['usedM']-reading['location'])*1000)
            reverse = check['staticReverse']
            self.assertAlmostEqual(reverse['finalPaidMm'],self.reference[kg]['reverse']['finalEstimateMm'])
            self.assertGreater(reverse['finalWallN'],0)
            self.assertAlmostEqual(check['actualMinusStaticMm'],
                                   1000*(reading['location']-reverse['locationM']))
            for sample,f in zip(check['between'],(.25,.5,.75),strict=True):
                self.assertEqual(sample['fraction'],f)
                self.assertAlmostEqual(sample['locationM'],
                                       (1-f)*reading['location']+f*reverse['locationM'],places=12)
            for result,t in zip(check['inferred'],reading['targets'],strict=True):
                self.assertEqual(result['mode'],t['pose']['mode'])
                self.assertEqual(result['reasons'],t['reasons'])
                self.assertAlmostEqual(result['wallN'],sum(t['pose']['rows']),places=6)
                self.assertAlmostEqual(result['paidMm'],t['paidMm'],places=6)
            for key in ('actual','inferred'):
                self.assertEqual({v['mode'] for v in check[key]}, {'flat','rear'})
                for result in check[key]:
                    if kg==120 or result['mode']=='rear':
                        self.assertEqual(result['reasons'],['off wall'])
                        self.assertEqual(result['wallN'],0)
                    else:
                        self.assertEqual(result['reasons'],[])
                        self.assertGreater(result['wallN'],0)
            if kg==120:
                self.assertEqual(r['summary']['stop'],'No unique final equilibrium')
                self.assertEqual(r['summary']['stage'],'reading')
                self.assertNotIn('estimateMm',reading)
                self.assertIsNone(r['summary']['riseMm'])
            else:
                self.assertEqual(r['summary']['stage'],'complete')
                self.assertAlmostEqual(r['summary']['riseMm'],r['ascentRiseMm'])

    def test_steps_and_interruptions(self):
        for r in self.rows:
            dt, events, s = r['dt'], r['events'], r['summary']
            ticks = [round(e['s']/dt) for e in events]
            self.assertEqual(ticks,sorted(set(ticks)))
            self.assertEqual(ticks[0],0)
            end = round(s['endS']/dt)
            self.assertLessEqual(ticks[-1],end)
            first, gaps = None, []
            for e,a,z in zip(events,ticks,ticks[1:]+[end],strict=True):
                self.assertAlmostEqual(e['s'],a*dt,places=10)
                if e['mode']=='free':
                    if first is not None and z>a:
                        gaps.append([a,z])
                elif first is None and e['s']>=12:
                    first = e['s']
            self.assertEqual(first,s['firstS'])
            if first is None:
                self.assertIsNone(s['freeMs'])
            else:
                self.assertEqual(s['gaps'], gaps)
                self.assertAlmostEqual(s['freeMs'], sum(z-a for a,z in gaps)*dt*1000)
            if s['stop']:
                self.assertNotEqual(s['stage'],'complete')
                for k in ('lowPercent','highPercent','finalPercent'):
                    self.assertIsNone(s[k])
                if s['stage'] in ('reading','ascent'):
                    if s['stage']=='reading':
                        self.assertEqual(s['endS'],22.)
                    else:
                        self.assertLessEqual(s['endS'],12.)
                    for key in ('packJ','stats','traceHash'):
                        self.assertIsNone(r[key])
            else:
                self.assertEqual((s['stage'],s['endS'],s['mode']),('complete',24.,'stick'))
                self.assertTrue(s['lowPercent']<=s['finalPercent']<=s['highPercent'])
                self.assertGreater(r['packJ'],0.)
                self.assertLess(r['stats']['maxAccelError'],1e-6)
                for key,field in [('minHoldLoadN','lowPercent'),('maxHoldLoadN','highPercent')]:
                    self.assertAlmostEqual(s[field],100*r['stats'][key]/events[0]['loadN'])


if __name__=='__main__':
    unittest.main()
