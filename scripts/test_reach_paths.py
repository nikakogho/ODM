import json
import unittest
import numpy as np

from scripts import reach_paths as study


class Reach(unittest.TestCase):
    def test_orientation(self):
        w = np.array([[[-1., -1, 0], [1,-1,0], [1,1,0]]])
        turn = np.array([[0.,1.,0.],[-1.,0.,0.],[0.,0.,1.]])
        basis = study.registration(np.concatenate([w,w@turn]))
        np.testing.assert_allclose(basis[0]@[0,1,0], [0,1,0])
        np.testing.assert_allclose(basis[1]@[1,0,0], [0,0,1])

    def test_counts(self):
        data = json.loads((study.ROOT/study.OUTPUT).read_bytes())
        self.assertEqual(data['sources'], study.sources())
        self.assertEqual(data['modes'], study.MODES)
        self.assertEqual(data['resolution'],32)
        for kg, n, used, expected in [('60',77,777,349),('120',84,886,461)]:
            case = data['cases'][kg]
            self.assertEqual(case['all']['scenes'], 304*13)
            self.assertEqual(case['previous']['scenes'], n*13)
            self.assertEqual(case['excluded']['scenes'], (304-n)*13)
            matched = case['common']
            self.assertEqual(matched['scenes'], used)
            self.assertEqual(matched['frames'], n)
            self.assertEqual(sum(matched['byProfile'].values()), used)
            for path in study.ROUTES:
                common = matched[path]
                paired = common['paired']
                self.assertEqual(common['original']['hits'], paired['cleared']+paired['persisted'])
                self.assertEqual(common['both']['hits'], paired['added']+paired['persisted'])
                for m in study.MODES:
                    self.assertEqual(case['all'][path][m]['hits'],
                        case['previous'][path][m]['hits']+case['excluded'][path][m]['hits'])
                    self.assertLessEqual(common[m]['hits'], case['moving'][path][m]['hits'])
                    self.assertLessEqual(common[m]['hand'], common[m]['hits'])
                for p, hits in common['both']['byProfile'].items():
                    self.assertLessEqual(hits, matched['byProfile'][p])
            self.assertEqual(matched['shoulder']['both']['lines'],dict(L=expected,R=0))
            self.assertEqual(matched['shoulder']['both']['parts']['L hand'],expected)
            self.assertEqual(matched['waist']['both']['hits'],0)
            self.assertEqual(case['wristShift']['shoulder']['shifted'],0)
            self.assertLessEqual(case['shoulderShift']['scenes'],used)
