"""Reconstruct each parent from its eight children and check the shared masks."""
from collections import Counter
from itertools import product
import unittest

from scripts import nine_map_consistency as audit
from scripts.test_nine_map_transfer import largest_box


class GridConsistency(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = audit.read(audit.OUTPUT)
        cls.dims = cls.report['fine']['dims']
        rows = audit.read(audit.BOUND)['rows']
        cls.masks = {(r['mask'],tuple(r['dims'])):int(r['blockedHex'],16)
                     for r in rows if r['cohort']=='combined'}

    def test_archive(self):
        self.assertEqual(audit.report(),self.report)
        self.assertEqual(self.report['poses'],730)
        for key in ('physicalFit','installedVolume','continuousClearance'):
            self.assertIsNone(self.report[key])

    def test_three_axis_subdivision(self):
        # Walk from parent coordinates out, independently of the inverse index.
        old = self.report['coarse']
        nx,ny,nz = old_dims = tuple(old['dims'])
        fx,fy,fz = fine_dims = tuple(self.dims)
        self.assertEqual(fine_dims,(2*nx,2*ny,2*nz))
        surface,guard = (self.masks[k,old_dims] for k in ('surface','guarded'))
        child_surface,child_guard = (self.masks[k,fine_dims] for k in ('surface','guarded'))
        histogram = Counter()
        freed = affected = lost = 0
        for z,y,x in product(range(nz),range(ny),range(nx)):
            i = (z*ny+y)*nx+x
            children = [((2*z+k)*fy+(2*y+j))*fx+2*x+h for k,j,h in product(range(2),repeat=3)]
            self.assertTrue(all(audit.parent(index,old_dims)==i for index in children))
            self.assertEqual(bool(surface>>i&1),any(child_surface>>j&1 for j in children))
            count = sum(child_guard>>j&1 for j in children)
            if guard>>i&1:
                freed += 8-count
                if not surface>>i&1:
                    self.assertEqual(count,8)
            elif count:
                histogram[str(count)] += 1
                if all(l<=v<h for l,h,v in zip(old['best']['lo'],old['best']['hi'],(x,y,z),strict=True)):
                    affected += 1
                    lost += count
        changed = self.report['change']
        self.assertEqual(histogram,changed['parentsByLostChildren'])
        self.assertEqual(sum(histogram.values()),changed['parentsWithNewExclusions'])
        self.assertEqual(sum(int(k)*n for k,n in histogram.items()),changed['newExclusions'])
        self.assertEqual(changed['newSurfaceHits'],0)
        self.assertEqual((freed,affected,lost),(59,12,42))
        self.assertEqual((changed['recovered'],changed['previousBestParentsAffected'],
                          changed['previousBestChildrenLost']),(freed,affected,lost))
        self.assertEqual(8*old['guardedOpen']+freed-changed['newExclusions'],
                         self.report['fine']['guardedOpen'])

    def test_restore_only_new_guards(self):
        # Histogram rectangles give an independent whole-cell maximum.
        old = self.masks['guarded',tuple(self.report['coarse']['dims'])]
        mask = self.masks['guarded',tuple(self.dims)]
        hits = {i for i in range(mask.bit_length()) if mask>>i&1}
        restored = {i for i in hits if old>>audit.parent(i,self.report['coarse']['dims'])&1}
        self.assertEqual(len(hits-restored),289)
        for blocked,box in [(hits,self.report['fine']['best']),
                            (restored,self.report['restoredDiagnostic'])]:
            self.assertEqual(largest_box(self.dims,blocked),box['cells'])
            self.assertAlmostEqual(box['cells']*self.report['fine']['stepMm']**3/1e6,box['litres'])
        self.assertAlmostEqual(self.report['coarse']['best']['litres'],
                               self.report['restoredDiagnostic']['litres'])
        self.assertEqual(self.report['fine']['best']['cells'],228)


if __name__=='__main__':
    unittest.main()
