import unittest
import json
import numpy as np
from scripts import hip_origin as hip, thigh_turn as turn, hip_replay as replay, hip_cases, thigh_hand, thigh_choice


class HipOriginTest(unittest.TestCase):
    def test_recovers_known_centre_and_rejects_plane(self):
        rng = np.random.default_rng(82)
        c = np.array([3.,7.,-12.])
        knees = c+55*hip.rig.unit(rng.normal(size=(70,3)))
        np.testing.assert_allclose(hip.sphere(knees),c,atol=1e-9)
        knees[:,2] = 0
        with self.assertRaises(ValueError):
            hip.sphere(knees)

    def test_no_target_in_fit_or_prediction(self):
        rng = np.random.default_rng(91)
        train = {k:rng.normal(size=(32,3)) for k in ('LKNE','RKNE','LTHI','RFWT','RBWT')}
        test = {k:rng.normal(size=(29,3)) for k in train if k!='LTHI'}
        centres = hip.centres(train,'L')
        def predict():
            return hip.estimate(train,test,hip.waist(train,'L'),hip.waist(test,'L'),'L','origin')
        a = predict()
        train['LTHI'][3] = np.nan
        test['LTHI'] = np.zeros((29,3))
        for key,x in hip.centres(train,'L').items():
            np.testing.assert_allclose(x,centres[key])
        train['LTHI'][3] = 0
        b = predict()
        test['LTHI'] += 20
        np.testing.assert_allclose(b,predict())
        self.assertGreater(np.linalg.norm(b-a),1e-6)

    def test_turn_leaves_axis_fixed(self):
        root = np.zeros((2,3))
        pts = dict(LKNE=np.array([[0.,-1,0],[0,-1,0]]),LANK=np.array([[0.,-2,0],[-1,-1,0]]))
        frames,weight = turn.rotations(pts,'L',root)
        np.testing.assert_allclose(weight,[0,1])
        np.testing.assert_allclose(frames['fixed'][0],frames['weighted'][0])
        np.testing.assert_allclose(frames['weighted'][1,:,2],[1,0,0],atol=1e-8)
        for f in frames.values():
            np.testing.assert_allclose(np.linalg.det(f),1)
            np.testing.assert_allclose(f[:,:,1],frames['fixed'][:,:,1])

    def test_held_out_results_and_inputs(self):
        for module in (hip,replay,turn,hip_cases,thigh_hand,thigh_choice):
            name = module.JS.stem if hasattr(module,'JS') else module.__name__.split('.')[-1]
            report = json.loads((hip.ROOT/'project'/(name.replace('_','-')+'.json')).read_bytes())
            self.assertEqual(report['sources'],module.hashes())
        saved = json.loads((hip.ROOT/'project/hip-origin.json').read_bytes())
        for clock in ('sampled','full'):
            for clip,c in saved[clock].items():
                self.assertNotEqual(c['trainedOn'],clip)
                for side in hip.SIDES:
                    v = c[side]
                    self.assertEqual(v['complete']+v['omitted'],c['clock']['kept'])
                    self.assertLess(v['separate']['radial']['rmse'],v['waist']['radial']['rmse'])
                    self.assertEqual(v['separate']['origin']['rmse']<v['waist']['origin']['rmse'],side=='L')
