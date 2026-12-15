"""Check sampled transfers independently of the drawing identities."""
import unittest
from unittest.mock import patch

import numpy as np

from scripts import panel_range as study


class PanelRange(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.runs = cls.data['runs']

    def test_reproduction(self):
        self.assertEqual(self.data, study.report())
        self.assertEqual((self.data['gearKg'],self.data['lowerGearKg']),(30,7.01))
        self.assertIsNone(self.data['fitVerified'])
        self.assertIsNone(self.data['materialStrain'])

    def test_angles(self):
        self.assertEqual([(r['kg'],r['profile'],r['dt']) for r in self.runs],study.JOBS)
        for r in self.runs:
            self.assertEqual(r['checked'],121)
            self.assertEqual([a[0] for a in r['angles']],list(range(0,3001,25)))
            frames, pitch = study.project(r)
            np.testing.assert_allclose(np.degrees(np.arccos(np.array(frames)[:,1,1])),
                                       pitch,rtol=0,atol=1e-9)
            self.assertAlmostEqual(r['startDeg'],np.degrees(r['angles'][0][2]),places=9)
            if r['kg']==120:
                old, = (m for m in study.read(study.entry.motion.OUTPUT)['runs']
                        if m['layout']=='prior' and m['dt']==r['dt'])
                if r['profile']=='short':
                    self.assertEqual(r['angles'],old['angles'])
                    np.testing.assert_allclose(frames,study.entry.orientations(old)[0],rtol=0,atol=1e-12)
            else:
                # Reusing the previous mass alignment would introduce a small systematic bias.
                frame = study.entry.lift.frame
                with patch.object(frame,'registration',return_value=frame.registration(120)):
                    with self.assertRaises(AssertionError):
                        study.project(r)

    def test_counterexample(self):
        self.assertEqual(self.data['changedWinners'],[])
        labels = [r['id'] for r in study.read(study.waist.OUTPUT)['drawings']]
        self.assertEqual(len(set(labels)),13)
        for run in self.runs:
            rows = run['drawings']
            self.assertEqual([d['id'] for d in rows],labels)
            for d in rows:
                a,b = d['uniform'],d['separate']
                for s in ('upright','moving'):
                    delta = b[s]-a[s]
                    self.assertEqual(int(delta>1e-6)-int(delta< -1e-6),
                                     {'middle':0,'chest-broad':1}.get(d['id'],-1))
                self.assertEqual(d['winner'],{'middle':'tie','chest-broad':'uniform'}.get(d['id'],'separate'))
                self.assertAlmostEqual(d['change'],b['moving']-a['moving'])
                if d['id']=='chest-broad':
                    self.assertTrue(1.85<d['change']<2.30)
                for x in (a,b):
                    self.assertAlmostEqual(x['moving'],x['along'])
                    self.assertGreater(x['along']-x['across'],.26)
            for k in study.ends.KINDS:
                worst = max(rows,key=lambda d:d[k]['moving'])
                self.assertEqual(worst[k]['moving'],run['worst'][k])
                self.assertEqual(worst['id'],'short' if k=='uniform' else
                                 ('larger-thigh' if run['kg']==60 else 'hip-broad'))

    def test_grid(self):
        for a,b in zip(self.runs[:4],self.runs[4:],strict=True):
            for x,y in zip(a['drawings'],b['drawings'],strict=True):
                for k in study.ends.KINDS:
                    self.assertLess(abs(x[k]['moving']-y[k]['moving']),.001)
                    self.assertEqual(x[k]['upright'],y[k]['upright'])
