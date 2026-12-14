"""Offline checks of the signed work and archived trip comparison."""
import unittest

import numpy as np

from scripts import return_energy as work


class EnergyTests(unittest.TestCase):
    def test_opposite_directions(self):
        # At time zero one side is taking up line, the other paying out.
        c = {k:np.zeros(3) for k in work.cases.COLUMNS}
        c['time'] = np.arange(3)
        c['left_load_work_j'] = np.array([2.,-6.,40.])
        c['right_load_work_j'] = np.array([-1.,-2.,10.])
        c['left_brake_work_j'] = np.array([0.,4.,0.])
        c['right_kinetic_change_j'] = np.array([0.,-1.,0.])
        c['battery'] = np.array([1.,-5.,50.])
        segment = work.window(c,1.,0.,2.)
        self.assertEqual(segment['takeJ'],2.)
        self.assertEqual(segment['payoutJ'],9.)
        self.assertEqual(segment['netBatteryJ'],-4.)
        self.assertEqual(segment['drawJ'],1.)
        self.assertEqual(segment['chargeJ'],5.)
        self.assertEqual(segment['sides']['left']['peakPayoutW'],6.)
        self.assertEqual(segment['balanceJ'],0.)

    def test_archive(self):
        d = work.READ(work.OUTPUT)
        self.assertEqual(work.sources(),d['sources'])
        self.assertEqual(work.cases.PLAN,d['plan'])
        earlier = work.READ(work.loss.OUTPUT)
        controls = [*work.READ(work.trip.OUTPUT)['rows'],earlier['control']]
        self.assertEqual(len(d['rows']),10)
        for r in d['rows']:
            old, = [x for x in (controls if r['mode']=='control' else earlier['rows'])
                    if (x['kg'],x['dt'])==(r['kg'],r['dt'])]
            self.assertEqual(r['framesHash'],old['framesHash'])
            self.assertEqual(r['numerical'],all(r['residuals'][k]<=v for k,v in d['limits'].items()))
            self.assertLess(max(r['checks'].values()),1e-8)
            periods = list(r['periods'].values())
            self.assertEqual(periods[0]['startS'],0)
            self.assertEqual(len(periods),3)
            for a,b in zip(periods,periods[1:]):
                self.assertEqual(a['stopS'],b['startS'])
            for k in ('drawJ','chargeJ','takeJ','payoutJ','brakeJ','gearJ','kineticJ','netBatteryJ','netLineJ'):
                self.assertAlmostEqual(sum(q[k] for q in periods),r['total'][k],7)
            for q in [r['total'],*periods]+([r['matchedAfter']] if r['mode']=='control' else []):
                self.assertAlmostEqual(q['takeJ']-q['payoutJ'],q['netLineJ'],7)
                self.assertAlmostEqual(q['drawJ']-q['chargeJ'],q['netBatteryJ'],7)
                self.assertAlmostEqual(work.balance(q),0.,7)
                self.assertAlmostEqual(q['bodyJ']-q['mismatchJ'],q['netLineJ']+q['tailJ'],7)
                self.assertAlmostEqual(sum(s['netDcJ'] for s in q['sides'].values())+q['batteryHeatJ'],
                                       q['netBatteryJ'],7)
        failed, = [r for r in d['rows'] if not r['numerical']]
        self.assertEqual((failed['mode'],failed['kg'],failed['dt']),('loss',120,.0005))
        self.assertGreater(failed['residuals']['maximum_interface_mismatch_j'],.02)

    def test_matched_interruption(self):
        rows = work.READ(work.OUTPUT)['rows']
        for control in (r for r in rows if r['mode']=='control'):
            loss, = [r for r in rows if r['mode']=='loss' and r['kg']==control['kg'] and r['dt']==control['dt']]
            self.assertEqual(loss['periods']['ascent'],control['periods']['ascent'])
            normal,stop = control['matchedAfter'],loss['periods']['interrupted']
            for key in ['startS','stopS']:
                self.assertEqual(normal[key],stop[key])
            self.assertAlmostEqual(stop['stopS']-stop['startS'],3.)
            self.assertGreater(stop['brakeJ'],normal['brakeJ'])
            self.assertLess(stop['payoutJ'],normal['payoutJ'])
            self.assertGreater(stop['controllerJ'],29.)
            down = control['periods']['descent']
            parts = control['descentParts']
            self.assertAlmostEqual(sum(x['netBatteryJ'] for x in parts.values()),down['netBatteryJ'],7)
            self.assertLess(parts['lowering']['netBatteryJ'],0)
            self.assertGreater(parts['settling']['netBatteryJ'],-parts['lowering']['netBatteryJ'])
            self.assertGreater(parts['release']['netBatteryJ'],0)
            self.assertLess(down['netLineJ'],0)
            self.assertGreater(down['drawJ'],down['chargeJ'])
            self.assertGreater(down['chargeJ'],0)
            self.assertGreater(down['copperJ'],down['chargeJ'])
            self.assertLess(down['brakeJ'],.01)
            self.assertGreater(control['periods']['hold']['netBatteryJ'],0)
