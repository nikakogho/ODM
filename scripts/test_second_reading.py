"""Regression checks on landing causality and ascending with other sole geometry."""
import unittest

from scripts import second_reading as study, shape_climb as shapes

read,climb = study.read,shapes.climb


class SecondReading(unittest.TestCase):
    def test_transition(self):
        finish = study.study.finish
        for t in (22,22.1,22.8):
            self.assertEqual(study.corrected(finish,t,1,2,None),finish(t,1,2))
        for t in (22.81,22.9,22.99):
            def at(s):
                return study.corrected(finish,s,1,2,2.1)
            self.assertAlmostEqual(at(t)[1],(at(t+1e-6)[0]-at(t-1e-6)[0])/2e-6,places=6)
        for t in (23,23.1,24):
            self.assertEqual(study.corrected(finish,t,1,2,2.1),(2.1,0.))

    def test_observations(self):
        data = read(study.OUTPUT)
        self.assertEqual(data['sources'],study.sources())
        earlier = {(r['kg'],r['dt']):r for r in read(study.study.OUTPUT)['runs'] if r['method']=='sample'}
        self.assertEqual(len(data['runs']),6)
        self.assertEqual({(r['kg'],r['dt']) for r in data['runs']},set(earlier))
        for r in data['runs']:
            old = earlier[r['kg'],r['dt']]
            self.assertEqual((r['method'],r['profile'],r['gearKg']),('second','middle',30))
            self.assertEqual(r['trace'][:229],old['trace'][:229])
            self.assertEqual(r['sample'],old['sample'])
            self.assertEqual(r['firstTargetMm'],old['targetMm'])
            self.assertEqual(r['firstTouch'],old['firstTouch'])
            for key in ('first','impulseNs','freeAfterWindowS','maxGapAfterWindowMm'):
                self.assertEqual(r['observation'][key],old['observation'][key])
            x = r['second']
            point = r['trace'][228]
            self.assertEqual((x['s'],x['pullN']),(22.8,point['pullN']))
            self.assertAlmostEqual(r['sample']['paidMm']+r['trace'][220]['actualMm'],
                                   x['paidMm']+point['actualMm'])
            a = climb.initial(r['kg'],r['profile'])[0][0].i21.a5b
            self.assertAlmostEqual(r['targetMm'],study.study.estimate(
                x['paidMm']/1000,x['pullN'],40,a.cable)*1000)

    def test_pause(self):
        for r in read(study.OUTPUT)['runs']:
            self.assertIsNone(r['stop'])
            self.assertEqual(r['end'],24)
            p = r['pause']
            self.assertEqual(p['count'],round(1/r['dt'])+1)
            self.assertGreater(r['minimumFloorAfter22N'],0)
            self.assertGreater(p['minWallN'],75)
            self.assertLess(r['stats']['maxResidualJ'],.003)
            self.assertLess(r['stats']['maxDriveErrorJ'],1e-7)
            error = max(abs(r['stats'][k]-r['initialLoadN']) for k in ('minHoldLoadN','maxHoldLoadN'))
            self.assertAlmostEqual(p['maxLoadErrorN'],error)
            self.assertLess(error,1.71)
            self.assertTrue(39.5<p['minPullN']<=p['maxPullN']<40.84)
            if r['kg']==120:
                self.assertTrue(.265<r['targetMm']-r['firstTargetMm']<.266)
                self.assertTrue(.055<r['observation']['freeAfterWindowS']<.057)
                self.assertTrue(117<r['trace'][-1]['wallN']<118)
                self.assertTrue(.999<r['trace'][-1]['loadN']/r['initialLoadN']<1)
                ref, = [x for x in read(study.prior.OUTPUT)['runs'] if x['dt']==r['dt']]
                self.assertLess(abs(r['targetMm']-ref['targetMm']),.0013)
                self.assertGreater(abs(r['observation']['edgeShiftMm'][0]),9)
            else:
                self.assertEqual(r['observation']['freeAfterWindowS'],0)
            self.assertGreaterEqual(error,abs(r['trace'][-1]['loadN']-r['initialLoadN']))


class ShapeClimb(unittest.TestCase):
    def test_evidence(self):
        data = read(shapes.OUTPUT)
        self.assertEqual(data['sources'],shapes.sources())
        self.assertEqual(len(data['runs']),8)
        self.assertEqual({(r['kg'],r['profile'],r['dt']) for r in data['runs']},
                         {(kg,p,dt) for kg in (60,120) for p in ('short','tall') for dt in climb.timed.STEPS})
        models = read(climb.timed.path.OUTPUT)['cases']
        for kg in (60,120):
            m = {r['profile']:r['model'] for r in models if r['kg']==kg}
            for profile in ('short','tall'):
                self.assertEqual([k for k,v in m[profile].items() if m['middle'][k]!=v],['sole'])

    def test_motion(self):
        for r in read(shapes.OUTPUT)['runs']:
            self.assertEqual((r['mu'],r['gearKg']),(.3,30))
            self.assertAlmostEqual(r['trace'][0]['pullN'],40,places=5)
            self.assertAlmostEqual(r['packJ'],r['dcJ']+r['packLossJ'])
            self.assertAlmostEqual(r['residualJ'],r['deltaJ']-r['workJ']+r['lossJ']-r['floorWorkJ'])
            self.assertLess(r['stats']['maxDriveErrorJ'],1e-7)
            self.assertLess(r['stats']['maxResidualJ'],.005)
            self.assertEqual(r['trace'][-1]['s'],r['end'])
            self.assertEqual((r['stop'],r['end'],len(r['trace'])),(None,12,481))
            self.assertGreater(r['stats']['minWeakShareFree'],.241)
            self.assertGreater(r['stats']['minHoldGapMm'],500)
            self.assertTrue(505<r['trace'][-1]['riseMm']<507)

    def test_grids(self):
        runs = read(shapes.OUTPUT)['runs']+read(shapes.prior.OUTPUT)['runs']
        for kg in (60,120):
            row = [r['trace'][-1]['riseMm'] for r in runs if r['kg']==kg]
            self.assertLess(max(row)-min(row),.8)
            for profile in ('short','middle','tall'):
                a,b = [r['trace'] for r in runs if r['kg']==kg and r['profile']==profile]
                for k,limit in [('riseMm',.005),('gapMm',.007),('pullN',1.57)]:
                    self.assertLess(max(abs(x[k]-y[k]) for x,y in zip(a,b,strict=True)),limit)
