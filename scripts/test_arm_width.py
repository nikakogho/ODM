"""Offline controls for the drawing-width comparison."""
import json
import unittest

from scripts import arm_width as study


class Width(unittest.TestCase):
    arm = ((.4,0.,0.),(.1,.4,.1))

    def test_scaling_changes_position_and_radius(self):
        line = [(.2,-1.,0.),(.2,1.,0.)]
        self.assertEqual(study.classify(line,self.arm,1.),('outside',False))
        self.assertEqual(study.classify(line,self.arm,.5),('inside',True))
        tangent = [(.25,-1.,0.),(.25,1.,0.)]
        self.assertEqual(study.classify(tangent,self.arm,.5),('unresolved',True))
        with self.assertRaises(ValueError):
            study.classify(line,self.arm,0.)

    def test_projected_overlap_and_end_caps(self):
        for y,z,expected in ((0.,.2,'outside'),(.399,0.,'inside'),(.401,0.,'outside')):
            line = [(0.,y,z),(.5,y,z)]
            self.assertEqual(study.classify(line,self.arm,.5),(expected,True))
            self.assertEqual(study.classify(line[::-1],self.arm,.5),(expected,True))

    def test_archived_comparison(self):
        data = json.loads(study.TABLE.read_bytes())
        self.assertEqual(data,study.report())
        self.assertEqual(data['frames'],3697)
        self.assertEqual(data['sample_n'],5428)
        self.assertEqual([(r['width_mm'],r['projected_overlap'],r['inside']) for r in data['rows']],
                         [(1000,7394,7394),(626,0,0),(742,7394,0)])
        for r in data['rows']:
            self.assertEqual(r['inside']+r['outside'],7394)
            self.assertEqual(r['unresolved'],0)
