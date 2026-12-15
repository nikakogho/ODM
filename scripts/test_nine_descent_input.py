"""Offline checks for the prescribed motion adapter."""
import unittest

import numpy as np

from scripts import nine_descent_input as src


class TestDescent(unittest.TestCase):
    def test_sources(self):
        saved = src.read(src.OUTPUT)
        self.assertEqual(saved['columns'],src.COLUMNS)
        for name,digest in saved['sources'].items():
            self.assertEqual(src.bytehash(src.ROOT/name),digest)
        self.assertIsNone(saved['spatialMotion'])

    def test_landmarks(self):
        cases = src.read(src.OUTPUT)['rows']
        self.assertEqual({(r['kg'],r['dt']) for r in cases},
                         {(k,s) for k in (60,120) for s in (.00025,.0005)})
        for r in cases:
            state, = [s for s in src.read(src.old.OUTPUT)['rows'] if s['rawHash']==r['rawHash']]
            self.assertEqual(r['floorHash'],state['floorHash'])
            self.assertEqual(r['returnSamples'],1+round(12/r['dt']))
            self.assertEqual(r['contactTick'],state['samples']['contact']['tick'])
            self.assertAlmostEqual(r['preContactSeconds'],r['contactTick']*r['dt']-12)
            self.assertGreater(r['minPullBeforeContactN'],0.)
            self.assertGreater(r['minWallBeforeContactN'],0.)
            self.assertLess(r['maxRateErrorBeforeContactMS'],r['maxRateErrorReturnMS'])
            self.assertGreater(r['maxRateErrorBeforeContactMS'],0.)

    def test_adapter_rejects_clock_pose_and_signal_changes(self):
        # Synthetic one-second samples exercise alignment without raw files.
        x = np.zeros((25,len(src.COLUMNS)))
        bus = np.zeros((24,6))
        bus[:,5] = 9.
        x[21:,13] = 10.
        records = [[i,'free',x[i,13]]+[0.]*9 for i in range(12,25)]
        samples = {'contact':dict(tick=21,paidM=0.,speed=0.,q=[0.]*4,v=[0.]*4)}
        check = lambda: src.compare(x,bus,records,samples,1.)
        self.assertEqual(check()['preContactSeconds'],9.)
        for arr,i,j in [(x,21,1),(x,15,10),(bus,7,2),(bus,6,5),(records,3,0)]:
            arr[i][j]+=1
            with self.assertRaises((AssertionError,ValueError,RuntimeError)):
                check()
            arr[i][j]-=1


if __name__=='__main__':
    unittest.main()
