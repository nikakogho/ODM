"""Control identities, signed work and stopping behavior of virtual returns."""
import unittest

import numpy as np

from scripts import contact_work as study


class ContactWork(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.previous = study.read(study.cases.late.OUTPUT)

    def test_signs(self):
        # Two fixed eyes. Positive travel extends both lines. One line gains
        # energy and the other loses energy, with unequal tensions and flux.
        lines = np.array([[[1.,3.,1.,4.,5.],[1.,2.,2.,1.,2.]],
                          [[1.,6.,0.,0.,0.],[.5,1.,0.,0.,0.]]])
        actual = study.split(lines,np.array([.2]))
        self.assertAlmostEqual(actual[0],3-1-.2*5+.3*2-2*study.DT)

    def test_controls(self):
        d = self.data
        self.assertEqual(d['sources'],study.sources())
        for k in ('stateHash','bodyLimitJ','eventS','plan'):
            self.assertEqual(d[k],self.previous[k])
        self.assertIsNone(d['gridAgreement'])
        self.assertIsNone(d['hardwareVerified'])
        for label,row in d['rows'].items():
            a,b = row['control'],row['coupled']
            self.assertEqual(a['traceHash'],self.previous[label]['traceHash'])
            self.assertEqual(row['rampS'],self.previous[label]['rampS'])
            self.assertEqual(a['initial'],b['initial'])
            self.assertNotEqual(a['traceHash'],b['traceHash'])
            self.assertGreater(b['maxAppliedDifferenceN'],0)
            self.assertGreater(abs(a['peak']['errorJ']),abs(b['peak']['errorJ']))
            x = a['afterContact']
            self.assertAlmostEqual(x['deltaJ'],x['lineJ']+x['otherJ'],places=11)
            self.assertGreater(x['lineJ'],x['deltaJ'])
            self.assertLess(b['afterContact']['sumCableErrorBoundJ'],2e-10)
            self.assertIsNone(b['afterContact']['lineJ'])
            for r in (a,b):
                self.assertFalse(r['withinBound'])
                self.assertGreater(abs(r['peak']['errorJ']),d['bodyLimitJ'])
                self.assertLess(r['windowS'],.05)
                self.assertLess(r['firstExcess']['afterS'],r['end']['afterS'])
                self.assertAlmostEqual(r['afterContact']['deltaJ'],
                                       r['end']['errorJ']-r['contact']['errorJ'])

    def test_rejected_step_is_not_an_observation(self):
        for row in self.data['rows'].values():
            a,b = row['control'],row['coupled']
            self.assertEqual(a['end']['pullN'],0.)
            self.assertIsNone(a['rejected'])
            r = b['rejected']
            self.assertEqual(r['incomingN'],b['end']['pullN'])
            self.assertGreater(r['incomingN'],r['floorN'])
            self.assertEqual(r['proposedN'],0.)
            self.assertGreater(b['minAppliedN'],r['floorN'])
            self.assertEqual(r['index'],b['samples']-1)
            self.assertAlmostEqual(r['index']*study.DT,b['end']['afterS'])
            for key,value in [('index',r['index']+1),('floorN',0.),('incomingN',0.),
                              ('proposedN',r['floorN'])]:
                with self.assertRaises(ValueError):
                    study.stop(dict(b,rejected={**r,key:value}))

    def test_contact_order(self):
        a,b = [self.data['rows'][label]['coupled'] for label in ('original','faster')]
        self.assertAlmostEqual(a['contact']['afterS']-a['firstExcess']['afterS'],.016)
        self.assertAlmostEqual(b['firstExcess']['afterS']-b['contact']['afterS'],.011)
