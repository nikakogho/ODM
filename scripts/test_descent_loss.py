"""Offline regression and counterexamples for the interrupted return."""
import unittest

import numpy as np

from scripts import descent_loss as d


class Interruption(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = d.READ(d.OUTPUT)

    def test_grid(self):
        self.assertEqual(self.report['sources'],d.sources())
        self.assertEqual(self.report['plan'],d.cases.PLAN)
        self.assertEqual(self.report['refinement'],d.extra.PLAN)
        self.assertEqual(self.report['limits'],d.low.pulse.LIMITS)
        rows = self.report['rows']
        self.assertEqual(len(rows),5)
        normal = {(v['kg'],v['dt']):v for v in d.READ(d.trip.OUTPUT)['rows']}
        normal[120,.000125] = self.report['control']
        self.assertEqual(set(normal),{(r['kg'],r['dt']) for r in rows})
        for row in rows:
            kg,dt = row['kg'],row['dt']
            ref = normal[kg,dt]
            self.assertEqual(row['prefixHash'],ref['beforePeakHash'])
            self.assertEqual(row['triggerS'],ref['peakDownS'])
            self.assertAlmostEqual(row['startMm'],ref['peakDownRiseMm'])
            self.assertAlmostEqual(row['startDownSpeed'],ref['peakDownSpeed'])
            self.assertAlmostEqual(row['endS']-row['triggerS'],3)
            self.assertEqual(row['fault'],'DRIVE_POWER_LOSS')
            self.assertEqual(row['terminal'],'I2_2C_FAULT_BRAKE_HELD')
            self.assertAlmostEqual(row['brakeFullS'],.75)
            self.assertLess(row['dropAtS'],row['brakeFullS'])
            self.assertGreater(row['minPointN'],0)
            self.assertGreater(row['minRowShare'],.1)
            self.assertTrue(row['checks']['quietLastSecond'])
            self.assertEqual(row['evaluations'],5*round(row['endS']/dt)+1)
            self.assertAlmostEqual(row['minimumHeightMm']+row['dropMm'],row['startMm'])
            self.assertLess(row['finalDropMm'],row['dropMm'])
            self.assertLess(abs(row['dropMm']-(45.2 if kg==60 else 78.4)),.2)
            self.assertAlmostEqual(max(v[1] for v in row['plot']),row['dropMm'],places=3)
            self.assertTrue(np.all(np.diff([v[0] for v in row['plot']])>0))
            self.assertEqual(row['passed'],all(row['checks'].values()))
            self.assertEqual(row['checks']['numerical'],all(row['energy'][k]<=limit
                             for k,limit in self.report['limits'].items()))

    def test_keep_failed_pair(self):
        rows = {(r['kg'],r['dt']):r for r in self.report['rows']}
        self.assertEqual(len(self.report['pairs']),3)
        self.assertFalse(rows[120,.0005]['passed'])
        self.assertEqual(rows[120,.0005]['firstExcessS'],{'maximum_interface_mismatch_j':.1385})
        for pair in self.report['pairs']:
            a,b = [rows[pair['kg'],dt] for dt in pair['steps']]
            self.assertAlmostEqual(pair['dropDifferenceMm'],abs(a['dropMm']-b['dropMm']))
            self.assertAlmostEqual(pair['peak_difference_n'],abs(a['peakTensionN']-b['peakTensionN']))
            self.assertTrue(pair['checks']['same_inputs'] and pair['checks']['same_outcome'])
            self.assertEqual(pair['checks']['peak'],pair['peak_difference_n']<=2)
            self.assertEqual(pair['checks']['rise'],pair['rise_difference_m']<=.002)
            self.assertEqual(pair['passed'],a['passed'] and b['passed'] and all(pair['checks'].values()))
        self.assertTrue(self.report['pairs'][0]['passed'])
        self.assertFalse(self.report['pairs'][1]['passed'])

    def test_event_timing_and_requests(self):
        z = np.zeros(4)
        trace = {k:z.copy() for k in (*d.low.pulse.LIMITS,'eligible','request_left','request_right',
                                     'sent_left','sent_right')}
        trace.update(time_s=np.arange(4)*.005,controller=np.ones(4),fault=np.array([0,0,1,1]))
        self.assertEqual(d.check_trace(trace,2,.005),{})
        for field,i in [('fault',1),('sent_right',2),('eligible',3)]:
            changed = {k:v.copy() for k,v in trace.items()}
            changed[field][i] = 1
            with self.assertRaises(ValueError):
                d.check_trace(changed,2,.005)


if __name__=='__main__':
    unittest.main()
