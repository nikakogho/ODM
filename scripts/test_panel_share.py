import json
import unittest

from scripts import path_clips, path_blend, panel_share, share_grid, share_exception


class ReplayTests(unittest.TestCase):
    def read(self,name,module):
        data = json.loads((path_clips.ROOT/'project'/(name+'.json')).read_bytes())
        self.assertEqual(data['sources'],module.hashes())
        return data

    def test_clip_pairing(self):
        data = self.read('path-clips',path_clips)
        self.assertEqual(sum(c['kept'] for c in data['schedule'].values()),662)
        self.assertEqual(sum(c['omitted'] for c in data['schedule'].values()),60)
        for key in ('combined','shorter','longer'):
            group = data[key]
            count = group['library']['n']
            self.assertEqual(group['paired']['gainBothClips']+group['paired']['lossEitherClip'],count)
            self.assertEqual(group['pooled']['peak']['bothBetter']-group['paired']['pooledGainWithClipLoss'],
                             group['paired']['gainBothClips'])
        self.assertEqual(data['combined']['paired']['gainBothClips'],596)
        self.assertEqual(data['combined']['paired']['pooledGainWithClipLoss'],19)

    def test_intermediate_sizes(self):
        data = self.read('path-blend',path_blend)
        for key in ('shorter','longer'):
            group = data[key]
            for name,row in group['standing'].items():
                self.assertEqual(row['selected'],row['gainBothClips']+row['lossEitherClip'])
                self.assertLessEqual(group['library'][name]['selected'],row['selected'])
            self.assertEqual(group['standing']['quarter']['gainBothClips'],group['anyTestedGain'])

    def test_share_controls(self):
        report = self.read('panel-share',panel_share)
        data = self.read('share-grid',share_grid)
        for mode in panel_share.GROUPS:
            group = report[mode]['all']
            self.assertLessEqual(group['sides']['worst'],group['together']['worst'])
            self.assertLessEqual(group['diagonal']['worst'],group['diagonalChord']['worst'])
        for case,expected in [('survey',5428*16),('recorded',13*662)]:
            d = data[case]['drawings']
            self.assertEqual(d['n'],expected)
            self.assertLessEqual(d['partial']['bothBetter']+d['partial']['eitherWorse'],expected)
        self.assertEqual(data['recorded']['drawings']['partial']['edge']['worse'],3)
        self.assertEqual(data['survey']['drawings']['diagonal']['eitherWorse'],5)
        self.assertEqual(report['shoulders']['all']['diagonalChord']['p95'],
                         data['recorded']['drawings']['diagonal']['path']['p95'])

    def test_targeted_exceptions(self):
        data = self.read('share-exception',share_exception)
        self.assertEqual(data['partial']['byModel']['shoulders']['both'],1783)
        self.assertEqual(data['partial']['alwaysLoss'],0)
        for key in ('partial','diagonal'):
            for mode in share_exception.MODES:
                values = data[key]['byModel'][mode]
                self.assertEqual(values['disagree'],0)
                for n in share_exception.GRIDS:
                    self.assertEqual(data[n][mode][key]['eitherWorse'],values['both'])


if __name__=='__main__':
    unittest.main()
