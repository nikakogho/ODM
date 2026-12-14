import json
import unittest
import numpy as np

from scripts import hand_replay as study


class Replay(unittest.TestCase):
    def test_capture_axes_are_pose_axes(self):
        for name in study.rig.source.PLAN['files']:
            raw = study.rig.source.load(name,study.rig.LABELS+study.EXTRA)
            valid = np.logical_and.reduce([np.isfinite(raw[k]).all(axis=1) for k in study.rig.LABELS])
            rays, flags = study.directions(raw,valid)
            p, _ = study.rig.project(raw)
            # Independently project the endpoints via the original position transform.
            alt = dict(raw)
            for s in 'LR':
                alt[s+'ANK'] = raw[s+'FIN']
                alt[s+'KNE'] = (raw[s+'WRB']+raw[s+'WRA'])/2
            mapped, _ = study.rig.project(alt)
            for s in 'LR':
                expected = study.rig.unit(mapped[s+'ANK']-mapped[s+'KNE'])
                np.testing.assert_allclose(rays[s],expected,rtol=0,atol=1e-10)
            self.assertEqual(len(flags),len(p['LBWT']))

    def test_original_schedule_and_motion_groups(self):
        rows = study.inputs()
        clock = [r for r in rows if r.get('scheduled')]
        self.assertEqual(len(clock),662)
        self.assertEqual(sum(r['flagged'] for r in clock),10)
        self.assertEqual(sum(r['group']=='left-bent' for r in clock),6)
        self.assertEqual(sum(not r['viewer'] and r['group']=='left-bent' for r in rows),66)
        saved = json.loads((study.ROOT/'project/hand-replay.json').read_bytes())
        poses = [r for r in rows if r['viewer']]
        self.assertEqual({r['group']:r['hands'] for r in poses},saved['directions'])
        replay = study.worker(poses)
        for req,group in zip(poses,replay,strict=True):
            self.assertEqual(study.summary(group),saved['byPose'][req['group']])

    def test_matched_counts(self):
        data = json.loads((study.ROOT/'project/hand-replay.json').read_bytes())
        self.assertEqual(data['clean']['n'],652*13)
        self.assertEqual(data['sampled']['n'],8606)
        self.assertEqual(data['sampled']['harness']['original'],1389)
        self.assertEqual(data['bent']['n'],858)
        for row in (data['bent'],data['sampled'],data['clean'],data['viewer']):
            for field,pair in row.items():
                if field=='n':
                    continue
                for mode in study.MODES[1:]:
                    test = pair[mode]
                    self.assertEqual(test['total'], pair['original']-test['cleared']+test['added'])
                if field.startswith('left'):
                    self.assertEqual(pair['left'],pair['both'])
                    self.assertEqual(pair['right']['total'],pair['original'])
        self.assertEqual(data['eligible'],[])
