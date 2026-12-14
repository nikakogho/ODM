"""Independent marker error checks and reproduction with local inputs."""
from hashlib import sha256
import json
from pathlib import Path
import unittest

import numpy as np
from scripts import torso_distance as sensitivity, torso_holdout as check

ROOT = check.torso.ROOT


class HeldOut(unittest.TestCase):
    def test_rotation_convention_and_constant_offset_cancellation(self):
        a = np.eye(3)
        b = np.array([[0., 1., 0.], [-1., 0., 0.], [0., 0., 1.]])
        c = np.array([[1., 0., 0.], [0., .8, -.6], [0., .6, .8]])
        train = np.stack((a, b))
        test = np.stack((b, a))
        target = np.array([5., 9., 1.])
        labels = train @ target
        np.testing.assert_allclose(check.predict(train, labels, test), test @ target, atol=1e-12)
        np.testing.assert_allclose(check.predict(train @ c, labels, test @ c), test @ target, atol=1e-12)
        with self.assertRaises(ValueError):
            check.predict([], [], test)

    def test_mask_targets_separately(self):
        frames = {key: np.stack((np.eye(3), np.eye(3))) for key in check.METHODS}
        target = np.array([[1., 0., 0.], [np.nan, np.nan, np.nan]])
        result = check.errors((frames, {'a': target}), (frames, {'a': target[::-1]}), 'a')
        self.assertEqual(check.summary(result)['n'], 1)
        with self.assertRaises(ValueError):
            check.errors((frames, {'a': target}), (frames, {'a': target*np.nan}), 'a')

    def test_results(self):
        data = json.loads((ROOT/'project/torso-holdout.json').read_bytes())
        spread = json.loads((ROOT/'project/torso-distance.json').read_bytes())
        for file, digest in data['sources'].items():
            self.assertEqual(sha256((ROOT/file).read_bytes()).hexdigest(), digest)
        for file in [Path(sensitivity.__file__), Path(check.__file__), ROOT/'project/torso-holdout.json']:
            self.assertEqual(spread['sources'][file.name], sha256(file.read_bytes()).hexdigest())
        for target in check.TARGETS:
            pooled = data['pooled'][target]
            self.assertEqual(pooled['n'], 662)
            for method in check.METHODS:
                mse = 0
                for clip, row in data['clips'].items():
                    self.assertNotEqual(row['trainedOn'], clip)
                    stats = row['targets'][target]
                    self.assertEqual(stats['n'], row['scheduledKept'])
                    mse += stats['n']*stats[method]['rmse']**2
                    est = spread['clips'][clip]['prediction'][target]
                    for rule in ('mean', 'median'):
                        self.assertEqual(est['shoulders'][rule]['median']<est['chest'][rule]['median'], target!='STRN')
                self.assertAlmostEqual((mse/pooled['n'])**.5, pooled[method]['rmse'], delta=.00002)

    def test_reproduce_available_clips(self):
        try:
            import ezc3d  # noqa
        except ImportError:
            self.skipTest('Local recordings and ezc3d needed')
        if not all((ROOT/'tmp/pose-study'/f'{k}.c3d').is_file() for k in check.rig.source.PLAN['files']):
            self.skipTest('Local recordings unavailable')
        for module, file in [(check,'torso-holdout'),(sensitivity,'torso-distance')]:
            self.assertEqual(module.report(), json.loads((ROOT/f'project/{file}.json').read_bytes()))
