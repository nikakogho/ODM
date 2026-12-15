"""Exact offline checks of the sampled, centred-volume relaxation."""
from fractions import Fraction
from itertools import product
from math import lcm, prod
import unittest

from scripts import nine_lower_capacity as study


def centres(dims):
    # Enumerate in the order of the archived bit mask. Units are half a cell.
    x,y,z = (range(1-n,n,2) for n in dims)
    return [(a,b,c) for c,b,a in product(z,y,x)]


def marked(bits,size):
    value = int(bits,16)
    if not 0<=value<1<<size:
        raise ValueError('Bit outside sampled volume')
    return {i for i in range(size) if (value>>i)&1}


class Certificate(unittest.TestCase):
    def check_solution(self,dims,free,row):
        points = centres(dims)
        full = marked(row['fullHex'],len(points))
        self.assertLessEqual(full,free)
        partial = {}
        for i,n,d in row['partial']:
            self.assertIn(i,free-full)
            self.assertNotIn(i,partial)
            self.assertTrue(0<n<d)
            partial[i] = Fraction(n,d)
        self.assertEqual(row['freeCells'],len(free))
        ranges,sides = [],[]
        for axis in zip(*(points[i] for i in free)):
            ranges.append([min(axis),max(axis)])
            sides.append([sum(v<0 for v in axis),axis.count(0),sum(v>0 for v in axis)])
        self.assertEqual(row['freeBySide'],sides[0] if sides else [0,0,0])
        self.assertEqual(row['halfStepRanges'],ranges)
        if free:
            self.assertEqual(row['freeByAxis'],sides)

        # Verify all three first moments before comparing volume. The dual
        # calculation uses one common denominator and integer arithmetic.
        for k in range(3):
            mass = sum(points[i][k] for i in full)
            self.assertEqual(mass+sum(f*points[i][k] for i,f in partial.items()),0)
        primal = len(full)+sum(partial.values(),Fraction())
        dual = [Fraction(n,d) for n,d in row['dual']]
        denom = lcm(*(d.denominator for d in dual))
        a,b,c = [int(d*denom) for d in dual]
        upper = 0
        for i in free:
            x,y,z = points[i]
            slack = denom-a*x-b*y-c*z
            upper += max(0,slack)
            if slack>0:
                self.assertIn(i,full)
            elif slack<0:
                self.assertNotIn(i,full)
            if i in partial:
                self.assertEqual(slack,0)
        self.assertEqual(primal,Fraction(upper,denom))
        self.assertEqual(primal,Fraction(*row['cells']))
        return primal


class SmallVolumes(Certificate):
    def solve(self,dims,selected,expected):
        points = centres(dims)
        free = {points.index(q) for q in selected}
        row = study.solve(dims,set(range(len(points)))-free)
        self.assertEqual(self.check_solution(dims,free,row),expected)
        return {points[i]:Fraction(n,d) for i,n,d in row['partial']}

    def test_symmetric_and_one_sided(self):
        self.solve([2,2,2],[],0)
        self.solve([3,1,1],[(0,0,0),(2,0,0)],1)
        self.solve([2,2,2],centres([2,2,2]),8)
        face = [(1,y,z) for y,z in product((-1,1),repeat=2)]
        self.solve([2,2,2],face,0)

    def test_unbalanced_line(self):
        # Opposite directions at unequal distances. The far cell can carry
        # at most one third the mass of a full near cell.
        part = self.solve([4,4,4],[(1,1,1),(-3,-3,-3)],Fraction(4,3))
        self.assertEqual(part,{(-3,-3,-3):Fraction(1,3)})

    def test_three_independent_fractions(self):
        # For total M the three negative-axis points must carry M/4, M/6,
        # and M/8. The first point reaches its unit cap when 11M/24 = 1.
        points = [(1,1,1),(-3,1,1),(1,-5,1),(1,1,-7)]
        part = self.solve([4,6,8],points,Fraction(24,11))
        self.assertEqual(part,{p:Fraction(n,11) for p,n in zip(points[1:],(6,4,3),strict=True)})


class SavedCapacity(Certificate):
    @classmethod
    def setUpClass(cls):
        cls.published = study.read(study.OUTPUT)
        cls.grid = study.read('project/nine-lower-map.json')
        cls.rows = {(r['shape'],r['mask']):r for r in cls.published['rows']}

    def test_masks(self):
        self.assertEqual(self.published['sources'],study.sources())
        self.assertCountEqual([(r['shape'],r['mask']) for r in self.published['rows']],
                              product(('short','middle','tall','common'),('guarded','surface','openTube')))
        dims = self.grid['dims']
        self.assertEqual(dims,[48,24,24])
        self.assertEqual(self.grid['offsets'],[-n//2 for n in dims])
        for ref in self.grid['rows']:
            key = ref['shape'],ref['mask']
            with self.subTest(shape=key[0],mask=key[1]):
                row = self.rows[key]
                free = set(range(prod(dims)))-marked(ref['blockedHex'],prod(dims))
                self.assertEqual(len(free),ref['freeCells'])
                cells = self.check_solution(dims,free,row)
                self.assertGreaterEqual(cells,ref['reflected']['cells'])
                self.assertLessEqual(cells,len(free))
                self.assertAlmostEqual(row['litres'],float(cells)*self.grid['stepMm']**3/1e6,places=10)

    def test_relaxations(self):
        def count(shape,mask):
            return Fraction(*self.rows[shape,mask]['cells'])

        for shape in ('short','middle','tall','common'):
            self.assertLessEqual(count(shape,'guarded'),count(shape,'surface'))
            self.assertLessEqual(count(shape,'surface'),count(shape,'openTube'))
            for mask in ('guarded','surface','openTube'):
                self.assertLessEqual(count('common',mask),count(shape,mask))

    def test_guarded_obstruction(self):
        for shape in ('tall','common'):
            row = self.rows[shape,'guarded']
            self.assertEqual(row['halfStepRanges'][2],[-23,-13])
            self.assertEqual(row['freeByAxis'][2],[row['freeCells'],0,0])
            self.assertGreater(row['uncentredL'],0.)
            self.assertEqual(row['litres'],0.)

    def test_stock_comparison(self):
        stock = study.read('project/nine-stock-scope.json')
        self.assertEqual(self.published['basis'],stock['basis'])
        for k in ('installedCapacity','continuousClearance','physicalFit'):
            self.assertIsNone(self.published[k])
        targets = {r['carriedM']:r for r in stock['rows']}
        for row in self.rows.values():
            self.assertEqual([v['carriedM'] for v in row['comparisons']],[10,32,50])
            for item in row['comparisons']:
                req = targets[item['carriedM']]
                for key in ('sampled','bounded'):
                    self.assertEqual(item[key],[x<=row['litres'] for x in req[key+'L']])
                self.assertEqual(item['labelsWithin'],sum(item['sampled'][1:]))
        for mask in ('surface','openTube'):
            tests = self.rows['common',mask]['comparisons']
            self.assertEqual([v['labelsWithin'] for v in tests],[3,0,0])


if __name__=='__main__':
    unittest.main()
