"""Mass, geometry, solver and stored-result checks for the distributed layouts."""
from collections import Counter
import unittest

from scripts import nine_front as front

groups = front.groups
around = groups.around


class Placement(unittest.TestCase):
    def test_group_screen(self):
        d = front.read(groups.OUTPUT)
        self.assertEqual(groups.report(),d)
        rows = d['rows']
        self.assertEqual(len(set((r['mode'],r['code']) for r in rows)),324)
        self.assertEqual(sum(not r['clash'] for r in rows),306)
        self.assertTrue(all(r['standing']==13 for r in rows if 'S' in r['code']))
        for r in rows:
            self.assertEqual(sum(r['passes'])+sum(r['failed'].values()),27)
            if r['code']=='BBBBB':
                self.assertEqual((r['any'],r['passes']),(0,[0,0,0]))
        self.assertEqual([(r['mode'],r['code']) for r in d['selected']],[('flat','FBBBF')])
        self.assertFalse(any(not r['clash'] and not r['any'] and min(r['passes'])==9 for r in rows))

    def test_control_and_sensitivity(self):
        d = front.read(front.OUTPUT)
        self.assertEqual(front.report(),d)
        a,b = d['results']
        self.assertEqual((a['affected'],a['balanced']),(0,dict(centred=9,rear=5,forward=9)))
        self.assertEqual((b['affected'],b['balanced']),(4,dict(centred=9,rear=9,forward=9)))
        self.assertEqual(Counter(w['mesh'] for w in b['witnesses']),{28:4,56:4})
        for w in b['witnesses']:
            self.assertEqual(w['pose'],'right-bent')
            self.assertIn([7,'L forearm'],w['body'])
        for x,y in zip(a['cases'],b['cases'],strict=True):
            self.assertAlmostEqual(x['rearMm']-y['rearMm'],30*9.5/19.3)
        for row in (a,b):
            for r in row['cases']:
                for s in r['solutions'].values():
                    self.assertGreater(s['wallMm'],0)
                    self.assertGreaterEqual(s['weakPct'],10)
                    self.assertLess(max(s['linear'],s['angular']),1e-6)
        for k in ('recordedClearance','loadedMotion','fitVerified'):
            self.assertIsNone(d[k])

    def test_inputs(self):
        self.assertEqual(len(set(around.options())),162)
        with self.assertRaises(ValueError):
            around.arrange({},'BBBBS')
        self.assertEqual(around.overlaps([dict(index=0,centre=[0,0,0],mm=[2,2,2]),
                                          dict(index=1,centre=[0,1,0],mm=[2,2,2])]),[(0,1)])
