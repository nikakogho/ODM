import json
import subprocess
import unittest

from scripts import panel_exception as study


def event(fold=(), belt=()):
    return dict(curved=dict(fold=fold, belt=belt, samePanel=list(set(fold) & set(belt)), shared=[]))


class PanelException(unittest.TestCase):
    def test_same_counts_do_not_mean_same_build_or_panel(self):
        separate = [event(['A']), event([], ['A'])]
        split = [event(['A'], ['B']), event()]
        matched = [event(['A'], ['A']), event()]
        for rows, both, same in [(separate, 0, 0), (split, 1, 0), (matched, 1, 1)]:
            row = study.summarize(rows, 'curved')
            self.assertEqual(row['both'], both)
            self.assertEqual(row['samePanel']['drawings'], same)
        repeated = study.persistence([matched, matched[::-1], matched], 'curved')
        self.assertEqual(repeated['samePanel']['allGrids']['drawings'], 0)
        self.assertEqual(repeated['samePanel']['anyGrid']['drawings'], 2)

    def test_crossing_triangle_witness_and_shared_edge_control(self):
        source = """
            const {inspect}=require('./scripts/panel_exception');
            const panel={name:'P',positions:[-2,-2,0, 2,-2,0, 0,2,0,
                0,-1,-1, 0,-1,1, 0,1,0],indices:[0,1,2,3,4,5]};
            const run=positions=>inspect({panels:[panel],zones:[{name:'Waist',positions,indices:[0,1,2]}]});
            const hit=run([.5,-1,-1, .5,-1,1, .5,.5,0]);
            const edge=run([-2,-2,0, 2,-2,0, 0,-3,0]);
            console.log(JSON.stringify({hit,edge}));
        """
        result = json.loads(subprocess.check_output(['node', '-e', source], cwd=study.ROOT, timeout=20))
        self.assertEqual(result['hit'], dict(fold=['P'], belt=['P'], samePanel=['P'], shared=['P']))
        self.assertEqual(result['edge'], dict(fold=['P'], belt=[], samePanel=[], shared=[]))

    def test_public_profile_controls(self):
        profiles = json.loads((study.rig.PROJECT / 'rig-profiles.json').read_bytes())['profiles']
        for n in study.GRIDS:
            rows = study.batch((n, profiles))
            result = study.reduce_grid(rows)
            self.assertEqual(result['previous']['belt']['drawings'], len(profiles))
            for layout in ('level', 'curved'):
                self.assertEqual(result[layout]['fold']['drawings'], 0)
                self.assertEqual(result[layout]['belt']['drawings'], 0)

    def test_original_survey_controls(self):
        saved = json.loads((study.rig.PROJECT / 'panel-exception.json').read_bytes())
        prior = json.loads((study.rig.PROJECT / 'current-survey.json').read_bytes())
        self.assertEqual(saved['n'], 5428)
        self.assertEqual(list(map(int, saved['grids'])), list(study.GRIDS))
        for n in ('28', '56'):
            study.verify(saved['grids'][n], prior[n]['rightStep'], saved['n'])
        for row in saved['grids'].values():
            for delta in row['levelToCurved'].values():
                self.assertFalse(any(delta.values()))
        for layout in ('level', 'curved'):
            across = saved['persistence'][layout]
            for flag in across.values():
                self.assertEqual(flag['allGrids'], flag['anyGrid'])
            self.assertEqual(across['belt']['allGrids'], dict(drawings=1, byPanel={'L front': 1, 'R front': 1}))
            self.assertEqual(across['shared']['allGrids'], dict(drawings=1, byPanel={'R front': 1}))


if __name__ == '__main__':
    unittest.main()
