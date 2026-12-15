"""Controls and paired checks for two fixed-size virtual arrangements."""
import unittest

from scripts import nine_boxes as study


class NineBoxes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)

    def test_history(self):
        self.assertEqual(self.data['sources'],study.sources())
        self.assertEqual(self.data['oldAffected'],12)
        self.assertEqual(self.data['fixedMm'],145)
        self.assertEqual((self.data['profiles'],self.data['poses']),(13,17))
        planes = self.data['planesMm']
        self.assertEqual((min(planes.values()),max(planes.values())),(130,165))
        self.assertIsNone(self.data['loadedMotion'])
        self.assertIsNone(self.data['fitVerified'])
        self.assertIsNone(self.data['unboxedKg']['customHarness'])

    def test_boxes(self):
        inventory = study.read(study.audit.OUTPUT)
        for k,expected in [('flat',(429,418.4,80)),('stack',(303,352.2,137.9))]:
            d = self.data['layouts'][k]
            fresh = study.describe(d['items'],[],inventory)
            self.assertEqual(fresh,{key:d[key] for key in fresh})
            self.assertEqual((d['widthMm'],d['heightMm'],d['depthMm']),expected)
            self.assertEqual((d['boxPairs'],d['collisions']),(36,[]))
            for source,kg in [('catalogue',19.3),('listing',24.3)]:
                self.assertEqual(self.data['massCases'][source]['boxedAllowanceKg'],kg)
                offset = self.data['layouts']['stack']['centreBehindPlaneMm'][source]
                self.assertGreater(offset,self.data['layouts']['flat']['centreBehindPlaneMm'][source])

    def test_crossings(self):
        for mode,total in [('flat',55),('stack',71)]:
            d = self.data['layouts'][mode]
            self.assertEqual((d['removed'],d['added']),(total-1,0))
            self.assertEqual(d['fixed']['both'],total)
            self.assertEqual(d['adjusted']['affected'],['heavy'])
            self.assertEqual(d['adjusted']['poses'],{'left-turn':1})
            self.assertEqual(d['adjusted']['both'],1)
            for g in ('28','56'):
                self.assertEqual(d['fixed'][g]['samples'],221)
                self.assertEqual(d['fixed'][g]['body'],17)
                self.assertEqual(d['fixed'][g]['harness'],total)
                r = d['adjusted'][g]
                self.assertEqual((r['body'],r['harness'],r['standing']),(0,1,0))
                self.assertEqual(r['harnessPairs'],{'1 / Waist':1})

    def test_unpaired_grids(self):
        def row(n,pose):
            return dict(profile='example',mesh=n,rows=[dict(pose=pose,results={'a':dict(body=[],harness=[])})])
        with self.assertRaisesRegex(ValueError,'Unpaired'):
            study.section([row(28,'first'),row(56,'second')],'a')

    def test_resized_hardware_rejected(self):
        items = study.read(study.OUTPUT)['layouts']['stack']['items']
        items[0]['mm'][0] -= 1
        with self.assertRaisesRegex(ValueError,'Changed equipment'):
            study.describe(items,[],study.read(study.audit.OUTPUT))
