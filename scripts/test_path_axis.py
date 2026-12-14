import json
import unittest
from itertools import product
import numpy as np

from scripts import path_axis, path_menu, path_span, path_fallback, step_replay, step_fold


class SizingTests(unittest.TestCase):
    def test_select_once_without_pose_information(self):
        rows = np.array([[[.78,.93],[1.04,1.12]],[[1.,1.],[1.,1.]]])
        for span in path_span.SPANS:
            for key,levels in path_span.options(span).items():
                choices = path_span.chosen(rows,levels,key)
                self.assertEqual(len(levels),9)
                for b,c in zip(rows,choices,strict=True):
                    def mismatch(scales):
                        return max(abs(v/scales[i]-1)*100 for i,j in product(range(2),repeat=2)
                                   for v in [b[i,j]])
                    self.assertAlmostEqual(mismatch(c),min(map(mismatch,levels)),places=7)
                self.assertTrue(np.array_equal(choices[1],[1.,1.]))
        settings = path_menu.settings(rows)
        self.assertTrue(np.array_equal(settings['split3'][0],[.9,1.1]))
        self.assertTrue(np.allclose(settings['continuous'][0],[.855,1.08]))

    def test_archived_replay(self):
        result = self.read('step-replay',step_replay.hashes())
        for n in ('28','56'):
            for group,poses in [('standing',1),('representative',16),('leftTurns',25)]:
                rows = result[n][group]
                self.assertEqual(sum(v['n'] for v in rows.values()),poses*228)
                for v in rows.values():
                    if not v['n']:
                        continue
                    for choice in ('small','full'):
                        s = v[choice]
                        self.assertEqual(s['unresolved']+s['harness']['added'],s['harness']['after'])
                        self.assertEqual(s['unresolved']+s['harness']['cleared'],s['harness']['before'])
            self.assertEqual(result[n]['standing']['apart']['n'],228)
        self.assertEqual(result['28']['fullSurvey']['after'],733)

    def read(self,key,expected):
        data = json.loads((path_menu.ROOT/'project'/(key+'.json')).read_bytes())
        self.assertEqual(data['sources'],expected)
        return data

    def test_new_fold(self):
        data = self.read('step-fold',step_fold.hashes())
        self.assertEqual(data['samples'],1)
        for n in ('28','56','112','224'):
            self.assertTrue(data['grids'][n]['0.25']['12'])

    def test_standing_fallback(self):
        data = self.read('path-fallback',path_fallback.hashes())
        for variant in ('half20Axis','quarter20Axis','quarter30Axis'):
            for mode in ('all','ends'):
                item = data[variant][mode]
                self.assertEqual(item['standing']['bothBetter'],item['switched'])
                self.assertEqual(item['standing']['eitherWorse'],0)
                self.assertEqual(item['shorter']+item['longer'],item['switched'])
                self.assertEqual(item['motion']['bothBetter']+item['motion']['eitherWorse'],item['switched'])
        base = dict(path=np.array([2.,2.]),edge=np.array([1.,1.]))
        cases = dict(path=np.array([[1.,.5,2.],[1.,1.,2.]]),edge=np.array([[1.,.4,.5],[.8,1.,1.]]))
        self.assertEqual(path_fallback.select(base,cases,True).tolist(),[-1,0])
        self.assertEqual(path_fallback.select(base,cases,False).tolist(),[1,0])

    def test_controls(self):
        base = self.read('path-menu',path_menu.hashes())
        span = self.read('path-span',path_span.hashes())
        axis = self.read('path-axis',path_axis.hashes())
        for metric in ('path','edge'):
            for phase in ('standing','motion'):
                for k in ('median','mean','p95','worst'):
                    expected = base[metric][phase]['linked9'][k]
                    self.assertEqual(span[metric]['10']['together'][phase][k],expected)
                    self.assertEqual(axis[metric]['originalUniform'][phase][metric][k],expected)
                for name in axis[metric].values():
                    v = name[phase]
                    self.assertLessEqual(v['bothBetter']+v['eitherWorse'],base['n'])
                    for k in ('path','edge'):
                        self.assertEqual(sum(v[k]['vsOriginal'].values()),base['n'])


if __name__=='__main__':
    unittest.main()
