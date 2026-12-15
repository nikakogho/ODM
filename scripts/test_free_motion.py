"""Independent motion, energy and early-exit checks for the 21 s interruption."""
import unittest

import numpy as np

from scripts import free_motion as study


class Position(unittest.TestCase):
    def test_position_and_trace(self):
        q = np.arange(4.)
        v = np.array([1.,-3.,.1,.5])
        out = np.array([2.,4.,.2,-.5])
        position = study.cases.position
        for mode in ('free','stick','slide'):
            for mean in (False,True):
                u = (out+v)/2 if mean and mode=='free' else out
                np.testing.assert_array_equal(position(q,v,out,mode,mean),q+study.DT*u)
        trace = np.array([[*q,*v,2.,0.],[*(q+study.DT*(v+out)/2),*out,1.99,0.]])
        free = np.array([True])
        study.verify_motion(trace,free,True,np.array([.01]))
        with self.assertRaises(AssertionError):
            study.verify_motion(trace,free,False,np.array([.01]))
        with self.assertRaises(AssertionError):
            study.verify_motion(trace,~free,True,np.array([.01]))
        with self.assertRaises(AssertionError):
            study.verify_motion(trace,free,True,np.array([-.01]))


class Results(unittest.TestCase):
    def test_pairs(self):
        d = study.read(study.OUTPUT)
        previous = study.read(study.cases.work.OUTPUT)
        self.assertEqual(d['sources'],study.sources())
        self.assertEqual(d['limits']['body'],previous['bodyLimitJ'])
        for k in ('stateHash','plan','eventS'):
            self.assertEqual(d[k],previous[k])
        self.assertIsNone(d['hardwareVerified'])
        self.assertIsNone(d['gridAgreement'])
        self.assertEqual(set(d['rows']),{'original','faster'})
        for label,row in d['rows'].items():
            old = previous['rows'][label]
            a,b = row['control'],row['mean']
            self.assertEqual(row['rampS'],old['rampS'])
            self.assertEqual(a['traceHash'],old['coupled']['traceHash'])
            self.assertNotEqual(a['traceHash'],b['traceHash'])
            self.assertEqual(a['initial'],b['initial'])
            self.assertEqual(a['freeSteps'],b['freeSteps'])
            self.assertEqual(a['samples'],b['samples'])
            self.assertFalse(a['checks']['body'])
            self.assertTrue(all(b['checks'].values()))
            self.assertLess(b['firstReaction']['gapMm'],a['firstReaction']['gapMm'])
            self.assertLess(b['errors']['body'],a['errors']['body'])
            for r in (a,b):
                self.assertEqual(r['errors']['body'],abs(r['peak']['errorJ']))
                for k,limit in d['limits'].items():
                    self.assertEqual(r['checks'][k],r['errors'][k]<limit)
                self.assertEqual(r['freeSteps']+r['contactSteps'],r['samples']-1)
                self.assertEqual(r['freeSteps']*study.DT,r['firstReaction']['afterS'])
                self.assertLess(r['contactSteps']*study.DT,.05)
                self.assertEqual(r['rejected']['index'],r['samples']-1)
                self.assertEqual(r['end']['pullN'],r['rejected']['incomingN'])
                self.assertEqual(r['rejected']['proposedN'],0.)
                self.assertGreater(r['end']['pullN'],r['rejected']['floorN'])
                self.assertFalse(r['complete'])
                self.assertFalse(r['passed'])
