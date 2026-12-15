"""Regression and adversarial checks for the short 120 kg drive audit."""
from copy import deepcopy
from itertools import product
from math import pi
import unittest

from scripts import nine_drive_gap as study


class DriveGap(unittest.TestCase):
    def test_bounds_against_pulses(self):
        # Negative battery power means energy is moving back to the pack.
        for steps in product((-7.,-2.,0.,3.),repeat=5):
            powers = [max(0.,-w) for w in steps]
            if not any(powers):
                continue
            dt = .5
            active = dt*sum(x>0 for x in powers)
            result = study.excess(sum(powers)*dt,active,max(powers),len(powers)*dt)
            average = sum(powers)/len(powers)
            exact = dt*sum(max(0.,x-average) for x in powers)
            seconds = dt*sum(x>average for x in powers)
            self.assertLessEqual(result['excessLowerJ'],exact+1e-9)
            self.assertGreaterEqual(result['excessUpperJ'],exact-1e-9)
            self.assertLessEqual(result['secondsAboveAtLeast'],seconds+1e-9)

    def test_missing_or_impossible(self):
        for args in [(0,0,0,12),(1,2,3,1),(10,1,2,12),(1,1,float('inf'),12)]:
            with self.assertRaises(ValueError):
                study.excess(*args)

    def test_report(self):
        data = study.read(study.OUTPUT)
        self.assertEqual(study.report(),data)
        self.assertEqual((data['kg'],data['shape']),(120,'short'))
        self.assertAlmostEqual(data['gearKg'],30.511495584)
        self.assertEqual((data['movingTestsRpm'],data['curveStartRpm']),([50,100],90))
        for key in ('pricedReturnJ','pricedReverseAcceptanceA','compatible'):
            self.assertIsNone(data[key])
        archived = {r['traceHash']:r for r in study.read(study.MOTION)['rows']}
        self.assertEqual(len(archived),4)
        for r in data['rows']:
            source = archived[r['traceHash']]
            self.assertAlmostEqual(source['stats']['maxSpeed'],r['peakOutputRpm']*2*pi*.03/60)
            self.assertLess(r['peakOutputRpm'],50)
            self.assertGreater(r['aboveOneWReverseS'],3.97)
            self.assertTrue(139 < r['returnedJ'] < 139.1)
            self.assertGreater(r['returnNetJ'],290)
            self.assertAlmostEqual(r['returnNetJ']+r['returnedJ'],r['drawJ'])
            self.assertTrue(92.44 < r['excessLowerJ'] <= r['excessUpperJ'] < 108.88)
            self.assertGreater(r['secondsAboveAtLeast'],2.20)

    def test_changed_evidence(self):
        archived = study.read(study.MOTION)['rows'][0]
        model = study.read(study.MODEL)['model']
        for key,value in [('negativeSteps',0),('returnedJ',0),('returnedJ',150),('minA',.1)]:
            bad = deepcopy(archived)
            bad['phases'][1][key] = value
            with self.assertRaises(ValueError):
                study.audit(bad,model,[50])
        with self.assertRaisesRegex(ValueError,'overlap'):
            study.audit(archived,model,[30])


if __name__=='__main__':
    unittest.main()
