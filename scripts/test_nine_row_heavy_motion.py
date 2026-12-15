"""Offline checks of 120 kg row motion, signed energy and retained contact failures."""
from hashlib import sha256
import json
import unittest
from unittest.mock import patch

from scripts import nine_row_heavy_motion as study


def digest(trace):
    return sha256(json.dumps(trace,sort_keys=True,separators=(',',':')).encode()).hexdigest()


class HeavyMotion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.rows = cls.data['rows']
        cls.reference = {r['case']:r for r in study.read('project/nine-row-heavy.json')['rows']}

    def test_motion_identity(self):
        self.assertEqual(self.data['sources'],study.sources())
        self.assertEqual((self.data['kg'],self.data['shape']),(120,'short'))
        for key in ('physicalFit','pricedDrive','rangeValidated'):
            self.assertIsNone(self.data[key])
        self.assertCountEqual([(r['case'],r['dt']) for r in self.rows],
                              [(c,t) for c in ('control','revised') for t in (.00025,.0005)])
        light = study.read('project/nine-row-motion.json')['rows']
        self.assertTrue({r['ascentHash'] for r in self.rows}.isdisjoint(r['ascentHash'] for r in light))
        for k in ('rawHash','ascentHash'):
            self.assertEqual(len({r[k] for r in self.rows}),4)
        for r in self.rows:
            ref = self.reference[r['case']]
            b = r['body']
            for k in ('order','stepMm','planeMm','gearKg','matchM','referenceM'):
                self.assertEqual(r[k],ref[k])
            self.assertEqual((b['capacityAh'],b['ratio']),(9,16))
            self.assertAlmostEqual(r['gearKg'],30+1.56+3.2*.45359237-2.5)
            self.assertAlmostEqual(b['upperKg']+b['lowerKg'],120+r['gearKg'])
            for key in ('upperKg','lowerKg'):
                self.assertAlmostEqual(b[key],ref[key])
            self.assertAlmostEqual(b['movingKg'],120+r['gearKg'])
            self.assertEqual(b['movingKg'],b['totalKg'])
            self.assertEqual(b['upperCentre'],[0,*ref['upper']])
            for a,z in zip(b['upperInertia'],ref['upperInertia'],strict=True):
                self.assertAlmostEqual(a,z,places=10)
            self.assertAlmostEqual(r['events'][0]['loadN'],ref['start']['loadN'],places=5)
            target = r['target']
            self.assertEqual((target['k'],target['lineShare']),(2,.995))
            self.assertAlmostEqual(target['groundN'],.005*9.80665*b['movingKg'])
            self.assertAlmostEqual(target['referenceM']*1000,ref['reverse']['paidMm'])
            self.assertEqual(target['mode'],ref['reverse']['mode'])
            self.assertAlmostEqual(target['pullN'],ref['reverse']['pullN'])
            self.assertAlmostEqual(target['deltaMm'],(r['referenceM']-r['matchM'])*1000)

    def test_signed_power_control(self):
        # The fourth column is the internal power, not the terminal power.
        samples = [(1.,50.,50.,52.),(-.5,52.,-26.,-25.),(0.,51.,0.,0.),(-.02,50.,-1.,-.99)]
        p = study.cases.power.summarize(samples,.25)
        self.assertEqual((p['drawJ'],p['returnedJ']),(12.5,6.75))
        self.assertEqual((p['negativeSteps'],p['belowMinusOneWSteps'],p['negativeS']),(2,1,.5))

    def test_recorded_comparison(self):
        expected = {('control',.0005):(57.,2753.625), ('control',.00025):(58.75,2753.269),
                    ('revised',.0005):(58.5,2756.150), ('revised',.00025):(59.,2756.144)}
        peaks = {}
        for r in self.rows:
            key = r['case'],r['dt']
            gap_ms,pack_j = expected[key]
            s = r['summary']
            self.assertEqual(s['stage'],'complete')
            self.assertEqual((s['freeMs'],len(s['gaps'])),(gap_ms,2))
            self.assertAlmostEqual(r['packJ'],pack_j,places=3)
            self.assertAlmostEqual(r['phases'][1]['returnedJ'],139.035,places=2)
            peaks[key] = s['landing']['peakN']
        # The peak ordering reverses on refinement even though timing is similar.
        self.assertGreater(peaks['revised',.0005],peaks['control',.0005])
        self.assertLess(peaks['revised',.00025],peaks['control',.00025])

    def test_energy(self):
        for r in self.rows:
            if r['summary']['stage']!='complete':
                self.assertIsNone(r['phases'])
                continue
            up, down = r['phases']
            self.assertEqual(up['negativeSteps'],0)
            self.assertGreater(down['negativeSteps'],0)
            net = 0.
            peak = 0.
            for p in (up,down):
                dt = r['dt']
                self.assertEqual(p['steps'],round(12/dt))
                self.assertTrue(0<=p['belowMinusOneWSteps']<=p['negativeSteps']<=p['steps'])
                self.assertAlmostEqual(p['negativeSteps']*dt,p['negativeS'])
                self.assertTrue(0<p['minV']<=p['maxV'])
                self.assertTrue(p['minA']<=p['maxA'])
                self.assertEqual(p['negativeSteps']>0,p['minW']<0)
                self.assertEqual(p['negativeSteps']>0,p['minA']<0)
                self.assertGreaterEqual(p['minW']+1e-7,min(p['minV']*p['minA'],p['maxV']*p['minA']))
                self.assertLessEqual(p['maxW'],p['maxV']*p['maxA']+1e-7)
                self.assertLessEqual(p['returnedJ'],max(0,-p['minW'])*p['negativeS']+1e-8)
                self.assertGreaterEqual(p['returnedJ'],p['belowMinusOneWSteps']*dt)
                self.assertTrue(0<p['drawJ']<=p['maxW']*(12-p['negativeS'])+1e-8)
                net += p['drawJ']-p['returnedJ']
                peak = max(peak,abs(p['minA']),abs(p['maxA']))
            self.assertAlmostEqual(peak,r['stats']['maxBusA'])
            self.assertAlmostEqual(net,r['dcJ'],places=6)
            self.assertGreater(r['packLossJ'],0)
            self.assertAlmostEqual(net+r['packLossJ'],r['packJ'],places=6)

    def test_observed_contact(self):
        for r in self.rows:
            dt,events,s = r['dt'],r['events'],r['summary']
            ticks = [round(e['s']/dt) for e in events]
            stop = round(s['endS']/dt)
            self.assertEqual(ticks,sorted(set(ticks)))
            self.assertEqual(ticks[0],0)
            self.assertLessEqual(ticks[-1],stop)
            first = None
            gaps = []
            for i,e in enumerate(events):
                self.assertAlmostEqual(e['s'],ticks[i]*dt,places=9)
                end = ticks[i+1] if i+1<len(ticks) else stop
                if i:
                    self.assertNotEqual(e['mode'],events[i-1]['mode'])
                if e['mode']=='free':
                    self.assertEqual(e['loadN'],0.)
                    if first is not None and ticks[i]<end:
                        gaps.append([ticks[i],end])
                elif e['s']>=12 and first is None:
                    first = e['s']
            self.assertEqual(s['firstS'],first)
            if first is None:
                self.assertIsNone(s['freeMs'])
                self.assertIsNone(s['gaps'])
            else:
                self.assertEqual(gaps,s['gaps'])
                self.assertAlmostEqual(sum(z-a for a,z in gaps)*dt*1000,s['freeMs'])
            if r['reading']:
                mode = next(v['mode'] for v in reversed(events) if v['s']<=22)
                self.assertEqual(s['mode'],mode)
                self.assertEqual(s['footN'],r['reading']['loadN'])
                self.assertAlmostEqual(s['paidErrorMm'],r['reading']['paidMm']-1000*r['referenceM'])
            if s['stage']=='complete':
                self.assertIsNone(s['stop'])
                self.assertEqual(s['endS'],24)
                self.assertEqual(s['mode'],'stick')
                landing = s['landing']
                contact = next(e for e in events if e['s']==first)
                self.assertEqual(landing['first']['tick'],round(first/dt))
                self.assertEqual(landing['first']['loadN'],contact['loadN'])
                self.assertGreaterEqual(landing['peakN'],contact['loadN'])
                window_end = round((first+landing['windowS'])/dt)
                free_after = sum(max(0,z-max(a,window_end)) for a,z in gaps)
                self.assertAlmostEqual(landing['freeAfterWindowS'],free_after*dt)
                self.assertEqual(s['riseMm'],r['stats']['maxRiseMm'])
                for key,field in [('lowPercent','minHoldLoadN'),('highPercent','maxHoldLoadN')]:
                    self.assertAlmostEqual(s[key],100*r['stats'][field]/events[0]['loadN'])
                self.assertTrue(s['lowPercent']<=s['finalPercent']<=s['highPercent'])
            else:
                self.assertTrue(s['stop'])
                for k in ('lowPercent','highPercent','finalPercent'):
                    self.assertIsNone(s[k])

    def test_stopped_reading_cannot_report_a_completed_energy_ledger(self):
        ref = self.reference['control']
        r = next(v for v in self.rows if v['case']=='control')
        raw = dict(ascent=dict(kg=120), result=dict(trip=None), phases=None)
        def run():
            payload = json.dumps(raw).encode()
            row = dict(r, summary=dict(stage='reading'), rawHash=sha256(payload).hexdigest(),packJ=None)
            with patch.object(study.cases,'filename') as path,patch.object(study.motion,'row',return_value=row):
                path.return_value.read_bytes.return_value = payload
                return study.row(None,ref,r['dt'],r['target'])
        result = run()
        for key in ('phases','dcJ','packJ','packLossJ'):
            self.assertIsNone(result[key])
        raw['phases'] = [{},{}]
        with self.assertRaises(ValueError):
            run()

    def test_local_trace_if_available(self):
        folder = study.ROOT/'tmp/row-heavy'
        if not (folder/'identity.json').is_file():
            self.skipTest('Private replay directory not present')
        for r in self.rows:
            raw = study.cases.filename(folder,r['case'],r['dt']).read_bytes()
            self.assertEqual(sha256(raw).hexdigest(),r['rawHash'])
            data = json.loads(raw)
            trip = data['result']['trip']
            up = data['ascent']
            self.assertEqual(digest(up['trace']),r['ascentHash'])
            self.assertEqual(data['phases'],r['phases'])
            self.assertEqual(data['result']['events'],r['events'])
            if trip:
                self.assertEqual(digest(trip['trace']),r['traceHash'])
                self.assertEqual(trip['prefixChecked'],481)
                prefix = {x['s']:x for x in up['trace']}
                overlap = [x for x in trip['trace'] if x['s']<=12]
                self.assertEqual((len(prefix),len(overlap)),(481,121))
                for x in overlap:
                    self.assertTrue(x.items()<=prefix[x['s']].items())
            if r['summary']['stage']=='complete':
                self.assertEqual(len(data['rotationRad']),round(24/r['dt'])+1)
                self.assertEqual(trip['pause']['count'],1+round(1/r['dt']))
                self.assertEqual(trip['trace'][-1]['s'],24)
                self.assertAlmostEqual(100*trip['trace'][-1]['loadN']/trip['initialLoadN'],
                                       r['summary']['finalPercent'])
                first,last = r['phases']
                self.assertAlmostEqual(first['drawJ']-first['returnedJ'],up['dcJ'],places=6)
                self.assertAlmostEqual(up['packJ']-up['dcJ'],up['packLossJ'],places=6)
                self.assertLess(up['packLossJ'],r['packLossJ'])
                self.assertAlmostEqual(last['drawJ']-last['returnedJ'],trip['dcJ']-up['dcJ'],places=6)
                self.assertAlmostEqual(trip['trace'][-1]['packJ'],r['packJ'])


if __name__ == '__main__':
    unittest.main()
