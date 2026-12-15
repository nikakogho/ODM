"""Check the public interruption summary against two tracked unoccupied controls."""
import unittest

from scripts import lower_stop as study


class LowerStop(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = study.read(study.OUTPUT)
        cls.old = study.read(study.cap.OUTPUT)
        cls.base = study.read(study.cap.loss.OUTPUT)

    def test_inputs(self):
        d = self.result
        self.assertEqual(d['sources'],study.sources())
        self.assertEqual((d['wearerKg'],d['equipmentKg'],d['dt']),(120,30,.00025))
        self.assertIsNone(d['hardwareVerified'])
        self.assertIsNone(d['gridAgreement'])
        self.assertEqual(d['previousTimeout'],self.old['incomplete'])
        self.assertIsNone(d['previousTimeout'][0]['dropMm'])
        self.assertEqual([r['limitNm'] for r in d['rows']],[None,40,32])

    def test_approach_and_event(self):
        d = self.result
        row = d['intervention']
        control, = self.old['rows']
        original, = [r for r in self.base['rows'] if r['dt']==d['dt'] and r['kg']==120]
        for key in ('prefixHash','startMm','startDownSpeed','endS','triggerS','kg','dt'):
            self.assertEqual(row[key],original[key])
            self.assertEqual(row[key],control[key])
        self.assertLess(row['unchangedSteps'],control['unchangedSteps'])
        self.assertAlmostEqual(row['unchangedSteps']*d['dt'],row['firstLimitAfterS']+row['triggerS'])
        self.assertEqual([r['traceHash'] for r in d['rows']],
                         [control['originalHash'],control['traceHash'],row['traceHash']])
        self.assertEqual(len({r['traceHash'] for r in d['rows']}),3)
        for r,record in zip(d['rows'],(original,control,row),strict=True):
            for key in ('dropMm','finalDropMm','passed','prefixHash'):
                self.assertEqual(r[key],record[key])
            self.assertAlmostEqual(r['peakAfterN'],record['peakTensionN'])
            self.assertEqual(len(r['dropSeriesMm']),round(3/d['displayStepS'])+1)
            self.assertEqual(r['dropSeriesMm'][0],0)
            self.assertAlmostEqual(r['dropSeriesMm'][-1],r['finalDropMm'],places=4)
            self.assertLessEqual(max(r['dropSeriesMm']),r['dropMm']+.00001)
            self.assertGreaterEqual(r['dropMm'],r['firstLow']['dropMm'])
            self.assertAlmostEqual(r['interfaceJ'],record['energy']['maximum_interface_mismatch_j'])
            self.assertEqual(r['passed'],all(record['checks'].values()))
        for k,v in row['changes'].items():
            self.assertAlmostEqual(v,row[k]-original[k])

    def test_result(self):
        rows = self.result['rows']
        self.assertTrue(all(r['passed'] for r in rows))
        self.assertEqual([round(r['dropMm'],2) for r in rows],[78.41,83.22,96.11])
        self.assertEqual([round(r['peakAfterN']) for r in rows],[1039,922,854])
        self.assertEqual([round(r['brakeJ'],2) for r in rows],[105.16,111.65,127.91])
        self.assertLess(rows[1]['quietFromS'],rows[2]['quietFromS'])
        self.assertGreater(rows[0]['quietFromS'],rows[2]['quietFromS'])

    def test_work(self):
        row = self.result['intervention']
        self.assertLess(row['auditError'],1e-8)
        self.assertEqual(set(row['sides']),{'left','right'})
        self.assertAlmostEqual(sum(r['workJ'] for r in row['sides'].values()),row['brakeJ'])
        for side in row['sides'].values():
            self.assertTrue(0<side['workJ']<=32*side['angleRad'])
            self.assertLess(side['maxStepErrorJ'],1e-10)
            self.assertGreater(side['lastMotionS'],row['firstLimitAfterS'])
        self.assertEqual(row['checks']['numerical'],
                         all(row['energy'][k]<=v for k,v in self.base['limits'].items()))
