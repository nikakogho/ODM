"""Offline coverage checks and a small synthetic diagnostic for the joined screen."""
from hashlib import sha256
from math import isfinite
import unittest

from scripts import nine_band_replay as study


BODY = {'Pelvis','Trunk','Neck','Head'} | {
    f'{side} {part}' for side in 'LR' for part in ('thigh','shin','foot','arm','forearm','hand','thumb')}
PRIMARY = {'Chest','Waist'} | {
    f'{side} {part}' for side in 'LR' for part in ('thigh band','yoke','front','back','hip')}
LABELS = {f'{side} / {name}' for side in 'LR' for name in BODY | PRIMARY}
GEAR = {f'{side} / gear {i}' for side in 'LR' for i in range(9)}


class Coverage(unittest.TestCase):
    def check_counts(self,row):
        self.assertEqual(row['gearChecks'],18*row['tested'])
        self.assertEqual([v['mesh'] for v in row['rows']],[28,56])
        for mesh in row['rows']:
            self.assertEqual(mesh['counts'],dict.fromkeys(BODY | PRIMARY,2*row['tested']))
            for name,n in mesh['broad'].items():
                self.assertTrue(0<n<=mesh['counts'][name])

    def check_events(self,row):
        indices = [e['index'] for e in row['events']]
        self.assertEqual(indices,sorted(set(indices)))
        stops = []
        for event in row['events']:
            i = event['index']
            self.assertTrue(0<=i<row['tested'])
            self.assertLessEqual(set(event['gear']),GEAR)
            confirmed = []
            any_observation = bool(event['gear'])
            for resolution,mesh in zip(('coarse','fine'),row['rows'],strict=True):
                v = event[resolution]
                labels = set(v['hits']) | set(v['caps']) | set(v['possible'])
                self.assertLessEqual(labels,LABELS)
                for name in labels:
                    self.assertIn(name.split(' / ')[1],mesh['broad'])
                for name in v['caps']+v['possible']:
                    self.assertIn(name.split(' / ')[1],BODY)
                self.assertTrue(all(isfinite(z) and z>=0 for z in v['hits'].values()))
                confirmed.append({k for k,z in v['hits'].items() if z>0})
                any_observation |= bool(labels)
            self.assertTrue(any_observation)
            common = confirmed[0] & confirmed[1]
            self.assertCountEqual(event['common'],common)
            if common or event['gear']:
                stops.append(i)
        if stops:
            self.assertEqual(stops,[row['tested']-1])
        return bool(stops)


class Saved(Coverage):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)

    def test_sources(self):
        self.assertEqual(self.data['sources'],study.sources())
        self.assertEqual(self.data['workerHash'],sha256(study.WORKER.encode()).hexdigest())
        for name,digest in self.data['sources'].items():
            self.assertEqual(sha256((study.ROOT/name).read_bytes()).hexdigest(),digest,name)

    def test_control(self):
        event = self.data['control']
        self.assertEqual((event['clip'],event['frame'],event['shape']),('01_02',1318,'tall'))
        self.assertEqual((event['index'],event['gear'],event['common']),(0,[],['L / L thigh band']))
        source, = [r for r in study.read('project/nine-offset-guard.json')['rows'] if r['shape']=='tall']
        for res,row in zip(('coarse','fine'),source['rows'],strict=True):
            depth, = [depth for e,depth in zip(row['events'],row['shrinkMm'],strict=True)
                      if (e['clip'],e['frame'])==('01_02',1318)]
            self.assertGreater(depth,0)
            self.assertEqual(event[res]['hits'],{'L / L thigh band':depth})

    def test_shared_hand_stop(self):
        d = self.data
        self.assertEqual(d['counts'],{'01_02':3383,'01_04':3383})
        self.assertEqual((d['testedFrames'],d['gridTested'],d['clear']),(6766,0,False))
        rows = {row['shape']:row['events'] for row in d['rows']}
        self.assertEqual(rows['short'],[])
        digests = set()
        for shape,depths in [('middle',[.017329,.017329]),('tall',[.367703,.463274])]:
            event, = rows[shape]
            self.assertEqual((event['clip'],event['frame'],event['index']),('01_04',3817,6765))
            self.assertEqual(event['common'],['L / L hand'])
            self.assertEqual(event['gear'],[])
            self.assertEqual([event[k]['hits']['L / L hand'] for k in ('coarse','fine')],depths)
            digests.add(event['poseDigest'])
        self.assertEqual(len(digests),1)

    def check_group(self,rows,tested,total,counts,grid):
        self.assertTrue(0<tested<=total)
        self.assertCountEqual([r['shape'] for r in rows],('short','middle','tall'))
        stopped = False
        for row in rows:
            self.assertEqual(row['tested'],tested)
            self.check_counts(row)
            stopped |= self.check_events(row)
            for event in row['events']:
                if grid and event['index']<2:
                    self.assertEqual((event['clip'],event['frame']),('synthetic',event['index']))
                else:
                    self.assertTrue(0<=event['frame']<counts[event['clip']]['total'])
                self.assertRegex(event['poseDigest'],r'^[0-9a-f]{64}$')
        self.assertTrue(stopped or tested==total)
        return stopped

    def test_coverage(self):
        d = self.data
        counts = study.read('project/rig-poses.json')['counts']
        pair = study.read('project/nine-band-pair.json')
        adjust = study.read('project/nine-band-adjust.json')
        self.assertEqual(d['chosen'],adjust['chosen'])
        self.assertEqual(d['litres'],adjust['results']['height']['litres'])
        self.assertEqual(d['gridPoses'],pair['gridPoses'])
        self.assertEqual(d['omittedFrames']+d['gridPoses'],2+sum(r['kept'] for r in counts.values()))
        self.assertEqual(sum(d['counts'].values()),d['testedFrames'])
        omitted = study.read('project/nine-offset-guard.json')['omitted'].copy()
        omitted[pair['extraClip']] -= len(set(pair['extraFrames']))
        self.assertEqual(d['omittedFrames'],sum(omitted.values()))
        if d['testedFrames']==d['omittedFrames']:
            self.assertEqual(d['counts'],omitted)
        for row in d['rows']:
            for event in row['events']:
                if event['clip']==pair['extraClip']:
                    self.assertNotIn(event['frame'],pair['extraFrames'])
        stopped = self.check_group(d['rows'],d['testedFrames'],d['omittedFrames'],counts,False)
        if stopped:
            self.assertEqual((d['gridTested'],d['gridRows'],d['gridHash']),(0,[],None))
        else:
            stopped = self.check_group(d['gridRows'],d['gridTested'],d['gridPoses'],counts,True)
        self.assertEqual(d['stopped'],stopped)
        self.assertEqual(d['complete'],d['gridTested']==d['gridPoses'])
        self.assertEqual(d['clear'],d['complete'] and not any(r['events'] for r in d['rows']+d['gridRows']))
        for key in ('physicalFit','loadedMotion','continuousClearance','donningRule','actualPacking'):
            self.assertIsNone(d[key])


class Synthetic(Coverage):
    @staticmethod
    def run_pair(pair):
        args = study.args_for('tall',[dict(pose=None)]*2,pair)
        return study.compute(args)['out']

    def test_standing_crossings_stop_at_first_frame(self):
        # Shift the test volumes into the standing drawing's thigh and first
        # right equipment box. Keep the duplicate pose as a stop sentinel.
        pair = [dict(centerMm=[-190,-362,-10],halfMm=[40,42,25]),
                dict(centerMm=[56,65,-200],halfMm=[40,42,25])]
        row = self.run_pair(pair)
        self.check_counts(row)
        self.assertTrue(self.check_events(row))
        self.assertEqual(row['tested'],1)
        event, = row['events']
        self.assertIn('L / L thigh',event['common'])
        self.assertIn('L / L thigh band',event['common'])
        self.assertEqual(event['gear'],['R / gear 1'])

    def test_separated_control(self):
        pair = [dict(centerMm=[sign*2000,0,0],halfMm=[40,42,25]) for sign in (-1,1)]
        row = self.run_pair(pair)
        self.check_counts(row)
        self.assertEqual((row['tested'],row['events']),(2,[]))


if __name__=='__main__':
    unittest.main()
