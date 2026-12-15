"""Independent geometry, force and moment checks on the four recorded top holds."""
from math import cos, dist, sin
from pathlib import Path
import unittest

from scripts import nine_twist_input as study


class HoldInputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[1]/'tmp/region-motion/first'
        if not root.is_dir():
            raise unittest.SkipTest('Requires the four original #630 recordings')
        cls.rows = [study.load(root,s,dt) for s in ('short','tall') for dt in (.00025,.0005)]

    def test_mirror_rows(self):
        for r in self.rows:
            for pair,half in ((r['eyes'],.5172681477244),(r['anchors'],.7398331423646),
                              (r['tips'][:2],.4),(r['tips'][2:],.4)):
                left,right = pair
                self.assertEqual(left[1:],right[1:])
                self.assertAlmostEqual(right[0],half,places=11)
                self.assertEqual(left[0],-right[0])
            self.assertEqual(r['eyes'][0][1:],[0.,0.])
            self.assertEqual((r['wallK'],r['wallCap']),(3750.,1500.))
            loads = [r['wallK']*(p[2]-r['wallZ']) for p in r['tips']]
            self.assertGreater(min(loads),0.)
            self.assertLess(max(loads),r['wallCap'])
            self.assertAlmostEqual(sum(loads),r['wallN'],places=9)
            self.assertAlmostEqual(min(loads)*2,r['weakRowN'],delta=.01)

    def test_body_moment(self):
        for r in self.rows:
            case, = [c for c in study.read(study.INPUTS[0])['rows']
                     if c['trial']['rawHash']==r['rawHash']]
            b = case['trial']['body']
            self.assertEqual(r['floorHash'],case['trial']['landing']['floorHash'])
            self.assertAlmostEqual(r['totalKg'],r['kg']+28.161495584)
            self.assertEqual(r['com'][0],0.)
            for key,theta,arm in (('lowerCentre',r['lowerRad'],[-v for v in b['lowerCentre']]),
                                  ('upperCentre',r['lowerRad']+r['jointDeltaRad'],b['upperCentre'])):
                _,y,z = arm
                offset = [0.,y*cos(theta)-z*sin(theta),y*sin(theta)+z*cos(theta)]
                if key=='upperCentre':
                    self.assertLess(dist(offset,r['upperArm']),1e-10)
                else:
                    lower = offset
            for i in range(3):
                moment = b['lowerKg']*lower[i]+b['upperKg']*r['upperArm'][i]
                self.assertAlmostEqual(moment/r['totalKg']+r['joint'][i],r['com'][i],places=10)
            upper = r['gravity']*r['upperMass']*r['upperArm'][2]
            self.assertAlmostEqual(upper,r['spring']*r['jointDeltaRad'],delta=.01)

    def test_spring_and_balance(self):
        for r in self.rows:
            weight = r['totalKg']*r['gravity']
            stiffness = 1/(r['paidM']/2500000.+1/1000000.)
            self.assertAlmostEqual(stiffness,r['lineK'],places=7)
            totals = [0.]*3
            for eye,anchor in zip(r['eyes'],r['anchors'],strict=True):
                span = dist(eye,anchor)
                self.assertAlmostEqual((span-r['paidM'])*stiffness,r['pullN'],delta=.1)
                for i in range(3):
                    totals[i] += (anchor[i]-eye[i])*r['pullN']/span
            self.assertLess(dist(totals,[0.,weight,r['wallN']]),.02)
            wall = sum(p[1]*(p[2]-r['wallZ'])*r['wallK'] for p in r['tips'])
            self.assertAlmostEqual(wall,r['com'][2]*weight,delta=.001)


if __name__=='__main__':
    unittest.main()
