"""Offline checks for the diagnostic branch after the tall return stop."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest
from unittest.mock import patch

from scripts import nine_expand_cases as strict, nine_tall_flat_cases as cases
from scripts import nine_tall_flat as study


CONTROL = 'project/nine-tall-motion.json'
STEPS = (.00025,.0005)
STOP = 'No unique final equilibrium'


def controls(kg):
    return {r['dt']:r for r in cases.read(CONTROL)['rows'] if r['kg']==kg}


def replay_gate(target, reading):
    """Supply the saved roots to the decision code without integrating motion."""
    obs = {k:reading[k] for k in ('paidMm','pullN','loadN','mode','pivot','location')}
    with patch.object(strict.inv,'estimate',return_value={'pitch':deepcopy(reading['roots'])}), \
         patch.object(strict.s,'solve',return_value=deepcopy(reading['targets'])) as solve:
        target('pitch',None,None,obs)
        solve.assert_called_once_with(None,None,reading['usedM'])
    return obs


class Control(unittest.TestCase):
    def test_original_rule_distinguishes_reading_and_final_pose(self):
        small, heavy = controls(60), controls(120)
        self.assertCountEqual(small,STEPS)
        self.assertCountEqual(heavy,STEPS)
        for dt in STEPS:
            good = small[dt]['reading']
            self.assertEqual(replay_gate(strict.target,good),good)
            row = heavy[dt]
            obs, summary = row['reading'],row['summary']
            self.assertEqual((summary['stage'],summary['stop'],summary['endS']),
                             ('reading',STOP,22.))
            self.assertEqual(obs['mode'],'stick')
            self.assertGreater(obs['loadN'],0)
            root, = [x for x in obs['roots'] if not x['reasons']]
            self.assertGreater(root['wallN'],0)
            self.assertEqual(root['positionM'],obs['usedM'])
            self.assertNotIn('estimateMm',obs)
            self.assertCountEqual([t['pose']['mode'] for t in obs['targets']],['flat','rear'])
            for t in obs['targets']:
                self.assertEqual(t['reasons'],['off wall'])
                self.assertEqual((t['rowsLoaded'],sum(t['pose']['rows'])),(0,0))
            with self.assertRaisesRegex(strict.NoEstimate,STOP):
                replay_gate(strict.target,obs)
            for key in ('finalPercent','lowPercent','highPercent','landing'):
                self.assertIsNone(summary[key])
            for key in ('traceHash','packJ','stats'):
                self.assertIsNone(row[key])

    def test_only_flat_candidate_and_no_mutation(self):
        for row in controls(120).values():
            obs = deepcopy(row['reading'])
            flat, = [t for t in obs['targets'] if t['pose']['mode']=='flat']
            self.assertEqual(cases.choose(obs),flat)
            self.assertEqual(obs,row['reading'])
            obs['targets'].reverse()
            self.assertEqual(cases.choose(obs),flat)
            with self.assertRaisesRegex(strict.NoEstimate,STOP):
                replay_gate(strict.target,obs)

    def test_no_other_exemptions(self):
        good = controls(120)[STEPS[0]]['reading']
        targets = {t['pose']['mode']:t for t in good['targets']}
        flat, rear = targets['flat'], targets['rear']
        root, = good['roots']
        for modified in (
                dict(mode='slide'),dict(loadN=0.),dict(roots=[]),dict(roots=[root,root]),
                dict(roots=[dict(root,wallN=0.)]),dict(roots=[dict(root,reasons=['friction'])]),
                dict(targets=[rear]),dict(targets=[flat,flat]),dict(targets=[flat,flat,rear]),
                dict(targets=[dict(flat,reasons=['off wall','joint']),rear]),
                dict(targets=[dict(flat,reasons=['friction']),rear]),
                dict(targets=[dict(flat,rowsLoaded=1),rear]),
                dict(targets=[dict(flat,pose=dict(flat['pose'],ground=0.)),rear]),
                dict(targets=[dict(flat,pose=dict(flat['pose'],rows=[0.,.01])),rear]),
                dict(targets=[flat,dict(rear,reasons=[])])):
            with self.subTest(mutation=modified), self.assertRaises(ValueError):
                cases.choose(deepcopy(dict(good,**modified)))
        with self.assertRaises(ValueError):
            cases.choose(controls(60)[STEPS[0]]['reading'])


class TerminalSampling(unittest.TestCase):
    def test_disjoint_wall_intervals_and_last_tick(self):
        samples = [dict(s=22+i*.5,mode='stick',floorN=4.,rearN=1.,frontN=3.,
                        tiltDeg=-.25,rateRadS=-.1,wallN=w)
                   for i,w in enumerate((5.,0.,7.,2.,0.))]
        samples[-1].update(rearN=0.,frontN=4.,tiltDeg=0.)
        trip = dict(end=24.,stop=None,trace=[],pause=dict(count=3,minWallN=0.),
                    stats=dict(minHoldLoadN=4.,maxHoldLoadN=4.))
        data = study.post(samples,.5,trip)
        self.assertEqual(data['firstZeroS'],22.5)
        self.assertEqual(data['zeroWallMs'],500.)
        self.assertEqual([(e['s'],e['touching']) for e in data['wallEvents']],
                         [(22.,True),(22.5,False),(23.,True),(24.,False)])
        self.assertEqual(data['hold']['bothEdgesTicks'],2)
        self.assertEqual(data['hold']['maxTiltDeg'],.25)
        self.assertEqual(data['hold']['maxRateRadS'],.1)
        with self.assertRaises(ValueError):
            study.post(samples[:-1],.5,trip)
        with self.assertRaises(ValueError):
            study.post(samples,.5,dict(trip,pause=dict(count=3,minWallN=1.)))

    def test_failed_solve_does_not_invent_a_hold(self):
        samples = [dict(s=22.,wallN=10.),dict(s=22.5,wallN=0.)]
        trip = dict(end=23.,stop='Floor solve returned 0 modes',trace=[])
        result = study.post(samples,.5,trip)
        self.assertEqual(result['last']['s'],22.5)
        self.assertIsNone(result['hold'])
        self.assertEqual(result['zeroWallMs'],0.)
        with self.assertRaises(ValueError):
            study.post(samples+[dict(s=23.,wallN=0.)],.5,trip)


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.rows = cls.data['rows']
        cls.controls = controls(120)

    def test_source_identity(self):
        pins = self.data['sources']
        self.assertEqual(pins,study.sources())
        self.assertEqual((self.data['kg'],self.data['shape']),(120,'tall'))
        root = Path(__file__).resolve().parents[1]
        for name in (CONTROL,'scripts/nine_tall_flat_cases.py','scripts/nine_tall_flat.py'):
            self.assertEqual(pins[name],sha256((root/name).read_bytes()).hexdigest())
        self.assertCountEqual([r['dt'] for r in self.rows],STEPS)
        for key in ('postHash','rawHash','prefixPitchHash'):
            self.assertEqual(len({r[key] for r in self.rows}),len(STEPS))
            for row in self.rows:
                self.assertRegex(row[key],r'^[0-9a-f]{64}$')
        for key in ('physicalFit','pricedDrive','rangeValidated'):
            self.assertIsNone(self.data[key])

    def test_paired_prefix_and_target(self):
        for row in self.rows:
            dt = row['dt']
            ref = self.controls[dt]
            self.assertEqual(row['strictStop'],STOP)
            self.assertEqual(row['strictRawHash'],ref['rawHash'])
            self.assertEqual(row['prefixTicks'],round(22/dt)+1)
            self.assertNotEqual(row['rawHash'],ref['rawHash'])
            for k in ('kg','gearKg','body','order','planeMm','stepMm','case','referenceM',
                      'matchM','target','ascentHash','ascentRiseMm','positionCheck'):
                self.assertEqual(row[k],ref[k],k)
            self.assertEqual([e for e in row['events'] if e['s']<=22],ref['events'])
            for k,v in ref['reading'].items():
                self.assertEqual(row['reading'][k],v,k)
            flat, = [t for t in ref['reading']['targets'] if t['pose']['mode']=='flat']
            self.assertEqual(row['selected'],flat)
            self.assertEqual(row['reading']['estimateMm'],flat['paidMm'])
            # The diagnostic must not quietly use the exact solver location.
            observed, = [t for t in ref['positionCheck']['actual'] if t['mode']=='flat']
            self.assertNotAlmostEqual(row['reading']['estimateMm'],observed['paidMm'])
            for key in ('mode','firstS','footN','positionErrorMm','paidErrorMm'):
                self.assertEqual(row['summary'][key],ref['summary'][key],key)

    def test_half_open_wall_intervals(self):
        for row in self.rows:
            post, dt = row['post'], row['dt']
            events = post['wallEvents']
            self.assertEqual(events[0],dict(s=22.,touching=True))
            self.assertEqual(events[-1]['touching'],post['last']['wallN']>0)
            ticks = [round((e['s']-22)/dt) for e in events]
            self.assertEqual(ticks,sorted(set(ticks)))
            self.assertLess(ticks[-1],post['count'])
            for i,(tick,e) in enumerate(zip(ticks,events,strict=True)):
                self.assertAlmostEqual(e['s'],22+tick*dt)
                self.assertIs(e['touching'],i%2==0)
            first = events[1]['s'] if len(events)>1 else None
            self.assertEqual(post['firstZeroS'],first)
            # The last sample marks the end, not another time interval.
            end = post['count']-1
            gaps = sum(b-a for a,b in zip(ticks[1::2],(ticks+[end])[2::2],strict=True))
            self.assertAlmostEqual(post['zeroWallMs'],gaps*dt*1000)

    def test_final_hold_from_recorded_edges(self):
        for row in self.rows:
            post, dt, result = row['post'], row['dt'], row['summary']
            first, last, hold = post['first'],post['last'],post['hold']
            self.assertEqual((first['s'],first['mode']),(22.,'stick'))
            self.assertAlmostEqual(first['floorN'],row['reading']['loadN'])
            self.assertGreater(first['wallN'],0.)
            for point in (first,last):
                self.assertAlmostEqual(point['floorN'],point['rearN']+point['frontN'])
                self.assertGreaterEqual(point['wallN'],0.)
                state = next(e for e in reversed(row['events']) if e['s']<=point['s'])
                self.assertEqual(point['mode'],state['mode'])
            self.assertEqual(post['count'],round((last['s']-22.)/dt)+1)
            if result['stop']:
                self.assertEqual(result['stage'],'after reading')
                self.assertIsNone(hold)
                self.assertIsNone(result['finalPercent'])
                continue
            self.assertEqual((result['stage'],result['endS'],last['s']),('complete',24.,24.))
            self.assertEqual(hold['count'],1+round(1/dt))
            self.assertTrue(0 <= hold['bothEdgesTicks'] <= hold['count'])
            self.assertTrue(0 <= hold['minWallN'] <= last['wallN'] <= hold['maxWallN'])
            self.assertTrue(hold['minFloorN'] <= last['floorN'] <= hold['maxFloorN'])
            self.assertGreaterEqual(hold['maxTiltDeg'],abs(last['tiltDeg']))
            self.assertGreaterEqual(hold['maxRateRadS'],abs(last['rateRadS']))
            self.assertEqual(hold['minFloorN'],row['stats']['minHoldLoadN'])
            self.assertEqual(hold['maxFloorN'],row['stats']['maxHoldLoadN'])
            initial = row['events'][0]['loadN']
            self.assertAlmostEqual(100*last['floorN']/initial,result['finalPercent'])
            start = next(e for e in reversed(row['events']) if e['s']<=23)
            modes = {e['mode'] for e in row['events'] if e['s']>=start['s']}
            self.assertEqual(hold['modes'],sorted(modes))
            self.assertTrue(0 <= post['zeroWallMs'] <= 2000.)
            ticks = post['zeroWallMs']/(dt*1000)
            self.assertAlmostEqual(ticks,round(ticks))
            if post['firstZeroS'] is not None:
                self.assertTrue(22 < post['firstZeroS'] <= 24.)
                self.assertLessEqual(post['zeroWallMs'],(24-post['firstZeroS'])*1000+1e-7)
            else:
                self.assertEqual(post['zeroWallMs'],0.)

    def test_diagnostic_hold_stays_off_wall(self):
        for row in self.rows:
            post = row['post']
            self.assertEqual(row['summary']['stage'],'complete')
            self.assertEqual(row['strictStop'],STOP)
            # Wall force returned briefly before the final loss.
            self.assertEqual([e['touching'] for e in post['wallEvents']],[True,False,True,False])
            self.assertLess(post['wallEvents'][-1]['s'],23.)
            self.assertEqual(post['zeroWallMs'],{.00025:1276.,.0005:1279.}[row['dt']])
            hold = post['hold']
            self.assertEqual((hold['minWallN'],hold['maxWallN']),(0.,0.))
            self.assertEqual(hold['modes'],['stick'])
            self.assertEqual(hold['bothEdgesTicks'],hold['count'])
            self.assertLess(hold['maxTiltDeg'],1e-9)
            self.assertGreater(hold['minFloorN'],0.)


if __name__=='__main__':
    unittest.main()
