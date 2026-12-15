"""Offline checks on the paired mechanical duty of the archived slower replays."""
from itertools import product
from math import pi
import unittest

from scripts import nine_duty as study


# Both sides, joules. Read directly from the four #518 slower records after
# matching their SHA-256 hashes. Each pair is (ascent, whole trip), so the
# return must be obtained by subtraction and cannot use the matched policy.
REFERENCE = {
    (60, .00025): ((410.319585303, .206644958), (1165.473153871, 1218.096018435)),
    (60, .0005): ((410.319311945, .206267288), (1165.478811801, 1218.099185216)),
    (120, .00025): ((711.251281450, .746628078), (2437.686851130, 2733.080718426)),
    (120, .0005): ((711.250047835, .745420578), (2437.698957765, 2733.081539326)),
}


class DutyPulses(unittest.TestCase):
    def test_signed_operating_points(self):
        # Independent extrema for torque, speed and either direction of power.
        # The electrical sign can differ from the mechanical one.
        dt = .125
        pulses = [
            (-13., 0., 3., dt),
            (.5, -120., -2., 0.),
            (12., 45., 8., 0.),
            (4., -90., 5., 0.),
            (-2., -10., 10., 0.),
        ]
        result = study.summarize([(m,rpm*pi*dt/30,dc,h) for m,rpm,dc,h in pulses],dt)
        self.assertEqual(result['steps'],len(pulses))
        for key,tick in [('peakNm',0),('peakRpm',1),('peakPositiveW',2),('peakNegativeW',3)]:
            point = result[key]
            m,rpm,dc,_ = pulses[tick]
            self.assertEqual(point['tick'],tick)
            self.assertEqual(point['torqueNm'],m)
            self.assertAlmostEqual(point['rpm'],rpm)
            self.assertAlmostEqual(point['watts'],m*rpm*pi/30)
            self.assertEqual(point['dcW'],dc)
        self.assertAlmostEqual(result['positiveJ'],560*pi*dt/30)
        self.assertAlmostEqual(result['negativeJ'],420*pi*dt/30)
        self.assertAlmostEqual(result['netJ'],140*pi*dt/30)
        self.assertAlmostEqual(result['dcJ'],24*dt)
        self.assertAlmostEqual(result['dcBackJ'],2*dt)
        self.assertEqual(result['reverseWhileDrawingS'],dt)
        self.assertEqual(result['nearLoadedDcJ'],3*dt)
        self.assertEqual(result['nearLoaded90S'],dt)

    def test_stationary_and_near_stationary(self):
        # A partial HOLD counts only its elapsed segment. A zero net angle
        # can also come from reversal and does not by itself establish HOLD.
        dt = .125
        pulses = [
            (1., 0., 1., dt),
            (-1., -pi*dt/30, 1., dt/4),
            (.99, 0., 1., dt),
            (2., 0., 1., 0.),
            (3., 1.01*pi*dt/30, 1., 0.),
        ]
        result = study.summarize(pulses,dt)
        self.assertAlmostEqual(result['holdS'],2.25*dt)
        self.assertAlmostEqual(result['loadedHoldS'],1.25*dt)
        self.assertAlmostEqual(result['nearLoadedS'],3*dt)
        self.assertAlmostEqual(result['narrowLoadedS'],2*dt)
        self.assertAlmostEqual(result['wideLoadedS'],4*dt)
        self.assertAlmostEqual(result['nearLoadedMaxNm'],2.)
        self.assertEqual(result['nearLoaded90S'],0.)

    def test_invalid_data(self):
        for records,dt in [([],1.), ([(1.,0.,1.,0.)],0.),
                           ([(1.,0.,1.,-.1)],1.), ([(1.,0.,1.,1.01)],1.),
                           ([(1.,0.,float('nan'),0.)],1.)]:
            with self.assertRaises(ValueError):
                study.summarize(records,dt)

    def test_mirrored_speed_bands(self):
        # This sample period makes angle numerically equal to rpm, including
        # the boundaries. Distinct torques identify the assigned samples.
        dt = 30/pi
        records = [(n,sign*n,2.,0.) for sign in (-1,1) for n in (1,10,20,30,31)]
        records.append((.5,0.,1.,dt))
        bins = study.speed_bands(records,dt)
        self.assertEqual(len(bins),9)
        self.assertEqual([b['peakNm']['torqueNm'] for b in bins],[31,30,20,10,1,10,20,30,31])
        for left,right in zip(bins[:4],reversed(bins[5:]),strict=True):
            self.assertEqual(left['upperRpm'],-right['lowerRpm'])
            self.assertEqual(left['lowerRpm'],-right['upperRpm'] if right['upperRpm'] else None)
            self.assertEqual(left['seconds'],right['seconds'])
            self.assertAlmostEqual(left['netJ'],-right['netJ'])
        self.assertAlmostEqual(bins[4]['seconds'],3*dt)
        self.assertAlmostEqual(bins[4]['loadedS'],2*dt)


class MechanicalDuty(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.rows = cls.data['rows']
        cls.old = {(r['kg'],r['dt']):r for r in study.read('project/nine-contact.json')['rows']
                   if r['policy']=='slower'}

    def test_identity(self):
        self.assertEqual(self.data['sources'],study.sources())
        self.assertEqual(self.data['shape'],'short')
        self.assertEqual((self.data['loadedMinNm'],self.data['nearMaxRpm']),(1.,1.))
        for field in ('pricedDrive','compatible','physicalFit','rangeValidated'):
            self.assertIsNone(self.data[field])
        self.assertCountEqual([(r['kg'],r['dt']) for r in self.rows],
                              product((60,120),(.00025,.0005)))
        self.assertEqual(len({r['dutyHash'] for r in self.rows}),4)
        for row in self.rows:
            old = self.old[row['kg'],row['dt']]
            self.assertEqual(old['summary']['stage'],'complete')
            self.assertNotEqual(old['rawHash'],old['pairedRawHash'])
            for name in ('policy','gearKg','rawHash','traceHash','observationHash'):
                self.assertEqual(row[name],old[name])

    def test_signed_work(self):
        for row in self.rows:
            (mech_up,mech_all),(dc_up,dc_all) = REFERENCE[row['kg'],row['dt']]
            self.assertAlmostEqual(row['differentialWorkJ'],mech_all,delta=1e-6)
            self.assertAlmostEqual(row['dcJ'],dc_all,delta=1e-6)
            self.assertAlmostEqual(mech_all+row['driveLossJ']+row['rotorJ'],dc_all,delta=1e-6)
            for key,seconds,mechanical,dc in [
                ('ascent',12,mech_up,dc_up),
                ('returnPhase',12,mech_all-mech_up,dc_all-dc_up),
                ('full',24,mech_all,dc_all),
            ]:
                phase = row[key]
                self.assertEqual(phase['steps'],round(seconds/row['dt']))
                self.assertAlmostEqual(2*phase['netJ'],mechanical,delta=1e-6)
                self.assertAlmostEqual(2*phase['dcJ'],dc,delta=1e-6)
                self.assertGreaterEqual(min(phase['positiveJ'],phase['negativeJ']),0.)
                self.assertAlmostEqual(phase['positiveJ']-phase['negativeJ'],phase['netJ'])
                self.assertTrue(0 <= phase['loadedHoldS'] <= phase['holdS'] <= seconds)
                self.assertTrue(0 <= phase['narrowLoadedS'] <= phase['nearLoadedS']
                                <= phase['wideLoadedS'] <= seconds)
                self.assertTrue(0 <= phase['nearLoaded90S'] <= phase['nearLoadedS'])
                self.assertTrue(0 <= phase['reverseWhileDrawingS'] <= seconds)
            # Each window uses its own torque reference for the 90% fraction.
            # Its above-threshold duration need not add between windows.
            self.assertGreater(row['full']['nearLoaded90S'],5.)
            self.assertTrue(.09 < row['full']['loadedHoldS'] < .11)
            for item in ('positiveJ','negativeJ','netJ','dcJ','dcBackJ','holdS','loadedHoldS',
                         'nearLoadedS','wideLoadedS','narrowLoadedS','nearLoadedDcJ',
                         'reverseWhileDrawingS'):
                self.assertAlmostEqual(row['full'][item],row['ascent'][item]+row['returnPhase'][item])

    def test_simultaneous_observations(self):
        for row in self.rows:
            full = row['full']
            for phase in (full,row['ascent'],row['returnPhase']):
                for name in ('peakNm','peakRpm','peakPositiveW','peakNegativeW'):
                    point = phase[name]
                    self.assertTrue(0 <= point['tick'] < phase['steps'])
                    self.assertAlmostEqual(point['watts'],point['torqueNm']*point['rpm']*pi/30)
                    self.assertLessEqual(abs(point['rpm']),abs(phase['peakRpm']['rpm']))
                    self.assertLessEqual(abs(point['torqueNm']),abs(phase['peakNm']['torqueNm']))
                    self.assertTrue(phase['peakNegativeW']['watts'] <= point['watts']
                                    <= phase['peakPositiveW']['watts'])
            old = self.old[row['kg'],row['dt']]
            self.assertAlmostEqual(full['peakNm']['torqueNm'],.03*(old['stats']['maxPullN']-40.))
            self.assertGreater(full['peakPositiveW']['watts'],0.)
            self.assertLess(full['peakNegativeW']['watts'],0.)
            self.assertGreater(row['returnPhase']['dcJ'],0.)
            self.assertLess(row['returnPhase']['netJ'],0.)

    def test_operating_bands(self):
        for row in self.rows:
            bins = row['speedBands']
            self.assertAlmostEqual(sum(b['seconds'] for b in bins),24.)
            centre, = [b for b in bins if (b['lowerRpm'],b['upperRpm'])==(-1,1)]
            self.assertAlmostEqual(centre['loadedS'],row['full']['nearLoadedS'])
            for key in ('netJ','dcJ'):
                self.assertAlmostEqual(sum(b[key] for b in bins),row['full'][key])
            for band in bins:
                self.assertTrue(0 <= band['loadedS'] <= band['seconds'])
                p = band['peakNm']
                self.assertAlmostEqual(p['watts'],p['torqueNm']*p['rpm']*pi/30)
                lo,hi = band['lowerRpm'],band['upperRpm']
                if lo is not None:
                    self.assertTrue(p['rpm'] >= lo if lo < 0 else p['rpm'] > lo)
                if hi is not None:
                    self.assertTrue(p['rpm'] <= hi if hi > 0 else p['rpm'] < hi)


if __name__=='__main__':
    unittest.main()
