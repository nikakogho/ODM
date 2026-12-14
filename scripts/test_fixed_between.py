"""Offline controls for time selection, fixed-size scoring and paired comparisons."""
import json
import unittest

import numpy as np

from scripts import fixed_between as study


class Controls(unittest.TestCase):
    def test_original_clock_with_missing_markers(self):
        raw = {k:np.zeros((26,3)) for k in study.rig.LABELS}
        raw['C7'][[1,12],2] = np.nan
        raw['LBWT'][25,0] = np.inf
        ids, mask, counts = study.complement(raw)
        self.assertEqual(ids.tolist(), [i for i in range(26) if i not in (0,1,12,24,25)])
        self.assertEqual(mask.tolist(), [False]+[True]*21+[False])
        self.assertEqual(counts, dict(total=26,incomplete=3,scheduled=2,between=21))

    def test_reference_evaluator(self):
        poses = json.loads(study.replay.POSES.read_bytes())['poses'][:2]
        expected = study.original.evaluate(dict(frames=poses))
        scores = study.worker(poses)
        self.assertEqual(list(scores),list(expected))
        for build, cases in scores.items():
            for row, original in zip(cases,expected[build],strict=True):
                for mode, fields in row.items():
                    self.assertEqual(fields,{k:original['fixed'][mode][k] for k in fields})

    def test_no_net_change_can_still_add_overlap(self):
        def case(i,a,b):
            def value(x):
                return dict(any=x>0,body=x>0,harness=False,rms=x)
            return ('sample',i,dict(trunk=value(a),pivot=value(b)))
        rows = [case(1,0,1),case(2,2,0),case(3,0,0)]
        result = study.summary(rows)
        self.assertEqual(result['trunk']['any'],result['pivot']['any'])
        self.assertEqual((result['removedVsTorso'],result['addedVsTorso']),(1,1))
        self.assertEqual((result['better'], result['tied'], result['worse']),(1,1,1))
        self.assertTrue(result['p95Lower'])
        self.assertEqual(result['worstIncrease']['frame'],1)

    def test_saved_counts_and_conclusions(self):
        result = json.loads((study.ROOT/'project/fixed-between.json').read_bytes())
        self.assertEqual(result['hashes'],study.sources())
        self.assertEqual(result['recordings'],study.rig.source.PLAN['files'])
        self.assertEqual({k:v['between'] for k,v in result['counts'].items()},
                         {'01_02':3415, '01_04':3833})
        for name, count in result['counts'].items():
            self.assertEqual(count['total'],count['incomplete']+count['scheduled']+count['between'])
            clip = result['byRecording'][name]
            profiles = list(clip['byProfile'].values())
            self.assertEqual(len(profiles),13)
            self.assertEqual(clip['n'],13*count['between'])
            self.assertEqual(clip['better'],clip['n'])
            self.assertEqual(clip['pivot']['any']+clip['trunk']['any'],0)
            self.assertTrue(all(r['p95Lower'] for r in profiles))
            for key in ('n','addedVsTorso','removedVsTorso','worse','better','tied'):
                self.assertEqual(clip[key],sum(r[key] for r in profiles))
            for r in [clip,*profiles]:
                self.assertEqual(r['trunk']['any']+r['addedVsTorso']-r['removedVsTorso'],r['pivot']['any'])
                self.assertEqual(r['worse']+r['better']+r['tied'],r['n'])
                self.assertEqual(r['p95Lower'],r['pivot']['rms']['p95'] < r['trunk']['rms']['p95'])
                for key in ('worstIncrease','worstPivot'):
                    self.assertNotEqual(r[key]['frame']%12,0)
                    self.assertIn(r[key]['profile'],clip['byProfile'])
        self.assertEqual(result['passed'],all(v['p95Lower'] and not v['addedVsTorso']
                                              for v in result['byRecording'].values()))


if __name__=='__main__':
    unittest.main()
