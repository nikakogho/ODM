"""Check starting conditions, drive work, tracking and support transitions."""
import unittest

from scripts import transfer_control as control


class DriveTransfer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.drive = control.read(control.study.OUTPUT)
        cls.control = control.read(control.OUTPUT)

    def test_sources_and_start(self):
        self.assertEqual(self.drive['sources'],control.study.sources())
        self.assertEqual(self.control['sources'],control.sources())
        self.assertLess(self.drive['unloadedN'],self.drive['minimumN'])
        self.assertEqual(len(self.drive['runs']),4)
        self.assertEqual({(r['trim'],r['dt']) for r in self.drive['runs']},
                         {(trim,dt) for trim in (False,True) for dt in control.timed.STEPS})
        for r in self.drive['runs']:
            a = r['trace'][0]
            self.assertAlmostEqual(a['pullN'],r['tailN'],places=6)
            self.assertTrue(.93<r['initialFloorN']/r['initialWeightN']<.94)
            self.assertLess(r['startMm'],self.drive['originalStartMm'])
            self.assertEqual((a['speed'],a['currentA']),(0.,0.))

    def test_control_and_motion(self):
        for c in self.control['runs']:
            a,b = sorted([r for r in self.drive['runs'] if r['dt']==c['dt']],key=lambda r:r['trim'])
            self.assertLess(b['stats']['maxTrackMm'],.4*a['stats']['maxTrackMm'])
            self.assertLess(b['dcJ'],a['dcJ'])
            for r in (a,b,c):
                self.assertEqual([e['mode'] for e in r['events']],['stick','slide','free'])
                self.assertEqual(len(r['trace']),121)
                self.assertTrue(all(x['gapMm']>0 and x['loadN']==0 for x in r['trace'][68:]))
                self.assertGreater(r['trace'][60]['loadN'],0)
                self.assertTrue(9.9<r['trace'][-1]['gapMm']<10.2)
            for r in (a,b):
                self.assertEqual(r['startMm'],c['startMm'])
                for x,y in zip(r['trace'],c['trace'],strict=True):
                    self.assertEqual((x['s'],x['requestMm']),(y['s'],y['requestMm']))
                    self.assertLessEqual(abs(x['actualMm']-x['requestMm']),r['stats']['maxTrackMm']+1e-9)
                self.assertAlmostEqual(r['trace'][0]['loadN'],c['trace'][0]['loadN'])
                self.assertGreater(r['events'][-1]['s'],c['events'][-1]['s'])

    def test_energy(self):
        for r in self.drive['runs']:
            self.assertIsNone(r['stop'])
            self.assertAlmostEqual(r['packJ'],r['packLossJ']+r['dcJ'])
            self.assertAlmostEqual(sum(i['busJ'] for i in r['intervals']),r['dcJ'])
            self.assertAlmostEqual(r['dcJ'],r['driveLossJ']+r['shaftJ']+r['differentialWorkJ'])
            self.assertAlmostEqual(r['deltaJ']-r['workJ']+r['bodyLossJ']-r['floorWorkJ'],r['residualJ'])
            self.assertAlmostEqual(r['tailJ'],2*r['tailN']*r['trace'][-1]['actualMm']/1000)
            self.assertGreater(r['tailJ'],0)
            self.assertEqual(sum(i['clipSteps'] for i in r['intervals']),0)
            s = r['stats']
            self.assertLess(s['maxDepthMm'],1e-6)
            self.assertLess(s['maxResidualJ'],.001)
            self.assertLess(s['maxDriveErrorJ'],1e-8)
            self.assertGreater(s['minWeakShareFree'],.30)
            self.assertLess(s['maxAccelError'],1e-7)
