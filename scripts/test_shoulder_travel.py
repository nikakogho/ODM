import json
import unittest

import numpy as np

from scripts import shoulder_travel as study


class Shoulder(unittest.TestCase):
    def test_independent_trunk_axes(self):
        p = dict(C7=np.array([[1.,2.,3.]]), T10=np.array([[1.,1.,3.]]),
                 CLAV=np.array([[1.,1.,4.]]), RBAC=np.array([[2.,1.,3.]]))
        for method in study.BASES:
            np.testing.assert_allclose(study.frame(p, method)[0], np.eye(3))

    def test_no_test_targets_required(self):
        rng = np.random.default_rng(308)
        train = {k: rng.normal(size=(30,3)) for k in ('upper','fore','wrist','elbow','shoulder')}
        test = {k: rng.normal(size=(12,3)) for k in ('upper','fore')}
        models = study.predict(train, test)
        fixed, pivot = models['fixed'], models['pivot']
        np.testing.assert_allclose(study.norm(pivot['shoulder']),study.norm(fixed['shoulder']))
        np.testing.assert_allclose(fixed['wrist']-fixed['shoulder'],pivot['wrist']-pivot['shoulder'])
        test['shoulder'] = test['wrist'] = np.full((12,3),np.nan)
        np.testing.assert_array_equal(study.predict(train,test)['pivot']['wrist'],pivot['wrist'])

    def test_report(self):
        data = json.loads((study.ROOT/study.OUTPUT).read_bytes())
        self.assertEqual(data['sources'], study.sources())
        markers = data['markers']
        for clip,item in markers.items():
            self.assertNotEqual(item['training'],clip)
            for method in study.BASES:
                self.assertEqual(item[method]['all']['frames'],item['used'])
                for group in item[method].values():
                    for target in ('shoulder','wrist','observedDirections'):
                        for model in study.METHODS:
                            v = group[target][model]
                            self.assertEqual(len(v),3 if group['frames'] else 0)
                            self.assertEqual(v,sorted(v))
        self.assertEqual(markers['01_02']['chest']['both']['frames'],0)
        for method in study.BASES:
            for group in ('elbows','buffered'):
                check = markers['01_04'][method][group]
                self.assertEqual(check['frames'],304)
                self.assertGreater(check['wrist']['pivot'][1],check['wrist']['fixed'][1])
        for kg,d in data['drawings'].items():
            n = d['common']['fixed']['scenes']
            self.assertGreater(n,0)
            for key,r in d['common'].items():
                self.assertEqual(r['scenes'],n)
                self.assertLessEqual(r['shoulderJoinedOutside']+r['shoulderAndInside'],r['shoulder'])
                self.assertEqual(d['all'][key]['scenes'],3952)
                if key != 'fixed':
                    pair=d['pairs'][key]
                    self.assertEqual(pair[key]['scenes'],pair['fixed']['scenes'])
                    self.assertLessEqual(n,pair[key]['scenes'])
                    self.assertLessEqual(pair[key]['scenes'],d['own'][key]['scenes'])
            self.assertEqual(d['common']['back']['shoulder'],0)
            self.assertGreater(d['common']['backWithin']['shoulder'],n*.99)
            self.assertTrue(all(r['waist']==0 for r in d['common'].values()))
