"""Independent clock, contact and impulse checks on the saved five-ms replays."""
from itertools import product
import json
from math import fsum, isfinite
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from scripts import nine_sample as study, nine_sample_cases as cases


class SampleClock(unittest.TestCase):
    def test_unobserved_phases_stay_missing(self):
        # The first load is at absolute tick 7, hence phase 3. Only
        # phase 1 has another opportunity during this short window.
        self.assertEqual(study.phase_ticks(7,[4.,0.,6.,0.,7.],4), [None,9,None,7])

    def test_only_aligned_positive_return_load_can_change_clock(self):
        # Synthetic missed and delayed arrivals. Pre-return loads and a
        # between-sample impulse never count, even with a solver trigger.
        dt = .0005
        engine = cases.base.study.r
        ctx = [SimpleNamespace(controller_period_s=.005)]
        def advance(ctx, load):
            return None,dict(floor=load)
        for late in (0.,7.):
            loads = {23990:1., 24001:99., 24010:late, 24020:late*2}
            def replay(key):
                for tick in range(24021):
                    if tick>=24001:
                        t = tick*dt
                        result = cases.base.phase(t,24001*dt)
                        self.assertEqual(result==(t,1.), not late or tick<=24010)
                    engine.floor.advance(ctx,loads.get(tick,0.))
            with patch.object(engine.floor,'advance',advance), patch.object(engine,'run',replay), \
                 patch.object(cases.base,'run',lambda job: engine.run(job)), \
                 patch.object(Path,'write_text') as output:
                cases.run((Path('.'),60,dt,None,None))
            saved = json.loads(output.call_args.args[0])
            self.assertEqual(saved,dict(tick=24010,loadN=late) if late else {})


class SampledLanding(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = study.read(study.OUTPUT)
        cls.rows = cls.report['rows']
        prior = study.read('project/nine-contact.json')['rows']
        cls.matched = {(r['kg'], r['dt']): r for r in prior if r['policy']=='matched'}
        cls.instant = {(r['kg'], r['dt']): r for r in prior if r['policy']=='slower'}

    def test_pairs_and_scope(self):
        self.assertEqual(self.report['sources'], study.sources())
        self.assertEqual(self.report['periodS'], .005)
        self.assertEqual(self.report['shape'], 'short')
        for key in ('availableSignal', 'pricedDrive', 'physicalFit', 'rangeValidated'):
            self.assertIsNone(self.report[key])
        self.assertCountEqual([(r['kg'],r['dt']) for r in self.rows],
                              product((60,120),(.00025,.0005)))
        self.assertEqual(len({r['rawHash'] for r in self.rows}), 4)
        for r in self.rows:
            base = self.matched[r['kg'],r['dt']]
            self.assertEqual(r['policy'],'sampled')
            for field in ('rawHash','sampleHash','observationHash'):
                self.assertRegex(r[field], r'^[a-f0-9]{64}$')
            self.assertEqual(r['pairedRawHash'], base['rawHash'])
            self.assertNotEqual(r['rawHash'], base['rawHash'])
            self.assertEqual(r['gearKg'], base['gearKg'])
            for key in ('body','order','stepMm','planeMm','matchM','referenceM','ascentHash'):
                self.assertEqual(r[key],base[key],key)

    def test_each_alignment_from_matched_loads(self):
        # Before detection no changed request is possible. Take every nth
        # sample of the matched load history, using absolute solver ticks.
        delays_ms = {(60,.00025):7.5, (60,.0005):2.5, (120,.00025):9.25, (120,.0005):9.5}
        for r in self.rows:
            kg,dt = r['kg'],r['dt']
            base = self.matched[kg,dt]
            first = base['summary']['landing']['first']['tick']
            stride = round(.005/dt)
            loads = base['landingLoadsN']
            end = first + loads.index(0.)
            expected = []
            for phase in range(stride):
                offset = (phase-first) % stride
                hit = next(i for i in range(offset,len(loads),stride) if loads[i]>0)
                expected.append(first+hit)
            self.assertEqual(r['phaseTicks'], expected)
            self.assertEqual(r['firstBurstPhases'],sum(t<end for t in expected))
            self.assertEqual(r['firstBurstPhases'],2)
            tick = expected[0]
            self.assertEqual(r['sample'],dict(tick=tick,loadN=loads[tick-first]))
            self.assertIs(r['missedFirst'], tick>=end)
            self.assertTrue(r['missedFirst'])
            self.assertAlmostEqual((tick-first)*dt*1000, delays_ms[kg,dt])

    def test_no_response_before_the_observation(self):
        for r in self.rows:
            dt = r['dt']
            base = self.matched[r['kg'],dt]
            trigger = r['trigger']
            first = round(trigger['contactS']/dt)
            self.assertEqual(trigger['contactS'],base['summary']['firstS'])
            self.assertEqual(trigger['loadN'],base['landingLoadsN'][0])
            sample = r['sample']['tick']
            self.assertEqual(r['arrivalS'],sample*dt)
            # The schedule is evaluated before the floor solve. A detection
            # on this command tick first affects the next controller update.
            command = sample+round(.005/dt)
            self.assertAlmostEqual(trigger['actionS'],(sample+1)*dt,places=10)
            self.assertAlmostEqual(trigger['commandS'],command*dt,places=10)
            count = command-first+1
            self.assertEqual(r['landingLoadsN'][:count],base['landingLoadsN'][:count])
            self.assertNotEqual(r['landingLoadsN'][count:],base['landingLoadsN'][count:])
            def prefix(row):
                return [e for e in row['events'] if round(e['s']/dt)<=command]
            self.assertEqual(prefix(r),prefix(base))

    def test_floor_intervals_and_impulse(self):
        for r in self.rows:
            dt,s = r['dt'],r['summary']
            first = round(s['firstS']/dt)
            times = [round(e['s']/dt) for e in r['events']]
            self.assertEqual(times,sorted(set(times)))
            ends = times[1:]+[round(s['endS']/dt)]
            gaps = [[a,z] for e,a,z in zip(r['events'],times,ends,strict=True)
                    if e['mode']=='free' and first<=a<z]
            self.assertEqual(s['gaps'],gaps)
            self.assertAlmostEqual(s['freeMs'],sum(z-a for a,z in gaps)*1000*dt)
            loads = r['landingLoadsN']
            self.assertEqual(len(loads),round(.05/dt))
            self.assertTrue(all(isfinite(f) and f>=0 for f in loads))
            for i,f in enumerate(loads,first):
                if any(a<=i<z for a,z in gaps):
                    self.assertEqual(f,0.)
            short = fsum(loads)*dt
            self.assertAlmostEqual(short,r['impulse50Ns'],places=10)
            self.assertAlmostEqual(short,s['landing']['impulseNs'],places=10)
            self.assertEqual(max(loads),s['landing']['peakN'])
            bins = r['impulseBinsNs']
            self.assertEqual(len(bins),5)
            self.assertEqual(r['binCounts'],[len(loads)]*5)
            self.assertTrue(all(isfinite(v) and v>=0 for v in bins))
            self.assertAlmostEqual(short,bins[0],places=10)
            self.assertAlmostEqual(fsum(bins),r['impulse250Ns'],places=10)

    def test_transferred_frame_bound(self):
        for r in self.rows:
            base = self.matched[r['kg'],r['dt']]
            lo,hi = r['rangeRad']
            a,b = base['rangeRad']
            self.assertLess(lo,hi)
            if a<=lo and hi<=b:
                self.assertEqual(r['frameSpaceMm'],base['frameSpaceMm'])
            else:
                self.assertIsNone(r['frameSpaceMm'])

    def test_recorded_tradeoff(self):
        expected_ms = {(60,.00025):2.25, (60,.0005):1., (120,.00025):36.75, (120,.0005):37.}
        for r in self.rows:
            key = r['kg'],r['dt']
            old,instant = self.matched[key],self.instant[key]
            s = r['summary']
            self.assertEqual((s['stage'],s['endS'],s['mode']),('complete',24.,'stick'))
            self.assertEqual(s['freeMs'],expected_ms[key])
            self.assertEqual(s['gaps'][0],old['summary']['gaps'][0])
            self.assertLess(s['freeMs'],old['summary']['freeMs'])
            self.assertEqual(s['lowPercent']<old['summary']['lowPercent'], r['kg']==60)
            for field in ('impulse50Ns','impulse250Ns'):
                self.assertLess(instant[field],r[field])
                self.assertLess(r[field],old[field])


if __name__ == '__main__':
    unittest.main()
