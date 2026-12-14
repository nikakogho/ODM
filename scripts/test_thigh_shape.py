"""Verify how the paired thigh summaries count overlapping and changing issues."""
import unittest

from scripts import thigh_shape as study


def case(bands=False, thighs=False, pelvis=False):
    return dict(bands=bands, thighs=thighs, left=False, right=pelvis, pelvis=pelvis, oppositeLeg=False)


class Pairing(unittest.TestCase):
    def test_categories_follow_each_build_across_shapes_and_poses(self):
        rows = [{pose: {ratio: case() for ratio in study.RATIOS} for pose in study.POSES}
                for _ in range(30)]
        for ratio in study.RATIOS:
            rows[0]['standing'][ratio] = case(bands=True)
            rows[1]['standing'][ratio] = case(bands=True, thighs=(ratio == '1'))
        rows[2]['standing']['1.2'] = case(bands=True, thighs=True)
        rows[2]['step']['1.2'] = case(pelvis=True)
        rows[3]['step']['1.2'] = case(bands=True, thighs=True)
        rows[3]['fineStep']['1.2'] = case(pelvis=True)
        result = study.summarize(rows)
        all_shapes = result['standing']['allShapes']
        self.assertEqual((all_shapes['bands'], all_shapes['bandsOnly']), (2, 1))
        self.assertEqual(result['standing']['1.2']['bandsOnly'], 2)
        union = result['eitherPose']['1.2']
        self.assertEqual((union['anyBandIssue'], union['issueClearThighs']), (4, 3))
        self.assertEqual(result['refinement']['1.2']['bands'], dict(added=0, cleared=1))
        self.assertEqual(result['refinement']['1.2']['anyBandIssue'], dict(added=0, cleared=1))

    def test_subgroup_guard(self):
        with self.assertRaisesRegex(ValueError, 'Small group'):
            study.summarize([{}]*29)
