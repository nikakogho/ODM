"""Numerical and event checks for the unoccupied floor return."""
import unittest

from scripts import landing_check as study

replay,read = study.replay,study.read


class FloorReturn(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = read(replay.OUTPUT)
        cls.assessment = read(study.OUTPUT)
        cls.runs = cls.assessment['runs']

    def test_sources(self):
        self.assertEqual(self.record['sources'],replay.sources())
        self.assertEqual(self.assessment['sources'],study.sources())
        self.assertEqual(len(self.runs),6)
        self.assertEqual({(r['kg'],r['dt']) for r in self.runs},
                         {(kg,dt) for kg in (60,90,120) for dt in replay.timed.STEPS})
        for r in self.runs:
            self.assertEqual((r['gearKg'],r['profile'],r['mu']),(30,'middle',.3))

    def test_request(self):
        for i in range(441):
            t = i*.025
            up,v = replay.schedule(t,3.1,3.)
            down,w = replay.schedule(23-t,3.1,3.)
            self.assertAlmostEqual(up,down)
            self.assertAlmostEqual(v,-w)
        self.assertEqual(replay.schedule(24.,3.1,3.),(3.1,0.))

    def test_ascent_and_independent_replay(self):
        baseline = read(replay.climb.OUTPUT)['runs']+read(replay.previous.OUTPUT)['runs']
        for r in self.runs:
            match = next(a for a in baseline if a['dt']==r['dt'] and a['kg']==r['kg'])
            self.assertEqual(r['prefixChecked'],481)
            for x,y in zip(r['trace'][:121],match['trace'][::4],strict=True):
                self.assertEqual(x,{k:y[k] for k in x})
            if r['kg']==90:
                raw = next(a for a in self.record['runs'] if a['dt']==r['dt'])
                for k in raw.keys()-{'trace'}:
                    self.assertEqual(raw[k],r[k])
                self.assertEqual(raw['trace'][-1]['s'],r['trace'][-1]['s'])

    def test_stop_before_pause(self):
        lower = read(replay.climb.control.study.OUTPUT)['minimumN']
        for r in self.runs:
            self.assertEqual(r['stop'],'traction or line force')
            self.assertTrue(22.5<r['end']<23.)
            self.assertIsNone(r['stats']['minHoldLoadN'])
            self.assertLess(r['trace'][-1]['pullN'],lower)
            self.assertGreater(r['trace'][-1]['loadN'],r['trace'][0]['loadN'])
            self.assertLess(abs(r['trace'][-1]['loadN']-r['weightN']),1.)
            self.assertGreater(r['trace'][-1]['actualMm'],.8)
            self.assertLess(r['stats']['maxDepthMm'],1e-6)

    def test_touch(self):
        for kg in (60,90,120):
            a,b = sorted((r for r in self.runs if r['kg']==kg),key=lambda r:r['dt'])
            self.assertLess(abs(a['end']-b['end']),.0011)
            for r in (a,b):
                obs = r['observation']
                self.assertAlmostEqual(obs['windowS'],.05)
                self.assertLess(obs['first']['verticalMps'],0)
                self.assertAlmostEqual(obs['first']['tick']*r['dt'],r['firstTouch']['s'])
                self.assertEqual(obs['freeAfterWindowS']>0,kg==120)
                self.assertGreater(r['firstTouch']['s'],21.)
                self.assertLess(r['firstTouch']['s'],21.5)
                self.assertEqual(r['events'][-1]['mode'],'stick')
                self.assertLess(r['floorWorkJ'],0)
                self.assertLess(r['stats']['positiveFloorJ'],3e-7)
            self.assertLess(abs(a['observation']['impulseNs']/b['observation']['impulseNs']-1),.007)
            self.assertGreater(abs(a['observation']['peakN']/b['observation']['peakN']-1),.3)

    def test_energy(self):
        for r in self.runs:
            self.assertAlmostEqual(r['packJ'],r['dcJ']+r['packLossJ'])
            self.assertAlmostEqual(r['dcJ'],r['driveLossJ']+r['rotorJ']+r['differentialWorkJ'])
            self.assertAlmostEqual(r['deltaJ']+r['lossJ']-r['floorWorkJ']-r['workJ'],r['residualJ'])
            self.assertLess(r['stats']['maxDriveErrorJ'],1e-7)
            self.assertLess(r['stats']['maxResidualJ'],.003)
            self.assertLess(r['tailJ'],r['top']['tailJ'])

    def test_returned_stances(self):
        from scripts import return_stance as stance
        data = read(stance.OUTPUT)
        self.assertEqual(data['sources'],stance.sources())
        for s,r in zip(data['cases'],self.runs,strict=True):
            self.assertEqual((s['kg'],s['dt']),(r['kg'],r['dt']))
            self.assertAlmostEqual(s['shiftMm'],r['observation']['edgeShiftMm'][0])
            self.assertTrue(9<s['shiftMm']<13)
            self.assertLess(abs(s['before']['floorN']-s['after']['floorN']),.03)
            self.assertGreater(s['excessAtZeroMm'],.8)
            self.assertLess(abs(s['excessAtZeroMm']-r['trace'][-1]['actualMm']),.006)
            self.assertGreater(s['lengthDifferenceMm'],s['excessAtZeroMm'])
