"""Offline face-connectivity checks for the pelvis grid and its mirrored half."""
from collections import Counter
from itertools import product
from math import prod
import unittest

from scripts import nine_free_shape as study


def independent(dims,blocked):
    nx,ny,nz = dims
    left,right = set(),set()
    for z,y,x in product(range(nz),range(ny),range(nx)):
        if not (blocked & 1):
            if x<nx//2:
                left.add((x,y,z))
            else:
                right.add((nx-1-x,y,z))
        blocked >>= 1
    return dict(left=left,right=right,mirrored=left & right)


def components(cells):
    # Union only positive coordinate neighbours. Coordinates outside the
    # current half cannot wrap or link through the opposite half.
    parents = {point:point for point in cells}

    def root(point):
        while parents[point]!=point:
            parents[point] = parents[parents[point]]
            point = parents[point]
        return point

    for x,y,z in cells:
        for nxt in ((x+1,y,z),(x,y+1,z),(x,y,z+1)):
            if nxt in cells:
                parents[root(nxt)] = root((x,y,z))
    return Counter(map(root,cells)).values()


class Connectivity(unittest.TestCase):
    def check_counts(self,result,cells,step):
        sizes = list(components(cells))
        largest = max(sizes,default=0)
        self.assertEqual(result['free'],len(cells))
        self.assertEqual(result['largest'],largest)
        self.assertEqual(result['components'],len(sizes))
        self.assertAlmostEqual(result['freeL'],len(cells)*step**3/1e6)
        self.assertAlmostEqual(result['largestL'],largest*step**3/1e6)

    def check_example(self,free):
        dims = (6,3,3)
        bits = (1<<prod(dims))-1
        for x,y,z in free:
            bits ^= 1<<(x+6*(y+3*z))
        row = study.analyze(dims,bits,10.)
        for label,cells in independent(dims,bits).items():
            self.check_counts(row[label],cells,10.)
        return row

    def test_no_row_layer_or_diagonal_connection(self):
        for a,b in [((2,0,0),(0,1,0)),((0,2,0),(0,0,1)),((0,0,1),(1,1,1)),
                    ((2,0,0),(1,1,1)),((0,0,0),(0,0,2))]:
            row = self.check_example([a,b])
            self.assertEqual(row['left']['largest'],1)

    def test_reflect_x_only_and_never_link_across_midplane(self):
        # The two left components touch one connected strip on the right.
        # Only two cells have mirrored clearance at matching y and z.
        row = self.check_example([(2,0,0),(2,2,0),(3,0,0),(3,1,0),(3,2,0),
                                  (1,0,0),(4,2,2)])
        self.assertEqual(row['left']['components'],2)
        self.assertEqual(row['mirrored']['free'],2)
        self.assertEqual(row['mirrored']['largest'],1)

    def test_empty_and_open_field(self):
        self.check_example([])
        full = self.check_example(product(range(6),range(3),range(3)))
        self.assertEqual(full['mirrored']['largest'],27)

    def test_invalid_half_fields(self):
        for dims,bits,step in [((3,2,2),0,10),((2,0,1),0,10),((2,1,1),4,10),
                               ((2,1,1),-1,10),((2,1,1),0,0)]:
            with self.assertRaises(ValueError):
                study.analyze(dims,bits,step)

    def test_published_grid_and_components(self):
        data = study.read(study.OUTPUT)
        self.assertEqual(data['sources'],study.sources())
        source = study.read('project/nine-band-pair.json')
        self.assertEqual(source['dims'],[48,24,24])
        self.assertEqual(source['gridPoses'],741)
        masks = {('guarded',k):int(h,16) for k,h in source['individual'].items()}
        common = int(source['blockedHex'],16)
        surface = int(source['surfaceHex'],16)
        self.assertEqual(common,masks['guarded','short']|masks['guarded','middle']|
                         masks['guarded','tall'])
        self.assertEqual(surface & ~common,0)
        masks['guarded','common'] = common
        masks['surface','common'] = surface
        self.assertCountEqual([(r['mask'],r['shape']) for r in data['rows']],masks.keys())
        for r in data['rows']:
            key = r['mask'],r['shape']
            self.assertLessEqual(masks[key].bit_length(),prod(source['dims']))
            groups = independent(source['dims'],masks[key])
            for name,cells in groups.items():
                self.check_counts(r[name],cells,source['stepMm'])
            if r['shape']=='common':
                expected = (575,575) if r['mask']=='guarded' else (2607,2456)
                self.assertEqual((r['mirrored']['free'],r['mirrored']['largest']),expected)

    def test_limits_use_smaller_connected_side_and_each_label_once(self):
        data = study.read(study.OUTPUT)
        self.assertEqual(data,study.report())
        for field in ('actualPacking','physicalFit','loadedMotion','fullReplay'):
            self.assertIsNone(data[field])
        stock = study.read('project/nine-stock-scope.json')
        small = study.read('project/nine-small-catalogue.json')
        unit = data['stepMm']**3/1e6
        self.assertCountEqual([v['carriedM'] for v in data['comparisons']],[10,32,50]*6)
        for r in data['comparisons']:
            length = r['carriedM']
            ref, = [v for v in stock['rows'] if v['carriedM']==length]
            if r['basis'] in stock['basis']:
                need = ref['boundedL'][stock['basis'].index(r['basis'])]/2
            else:
                label, = [v for v in small['rows'] if r['basis'].endswith(str(v['litres'])+' L')]
                # Interpolate nominal litres from the two archived lengths.
                ten = label['coveredMl']/1000
                need = ten+(length-10)*(label['pair32L']/2-ten)/22
            self.assertAlmostEqual(r['perSideL'],need,places=10)
            self.assertLess((r['cellsPerSide']-1)*unit,need)
            self.assertGreaterEqual(r['cellsPerSide']*unit,need)
            for name,mirrored,separate in [('guarded',575,585),('surface',2456,2768)]:
                rooms = r['roomPerSideL'][name]
                self.assertAlmostEqual(rooms['mirrored']+need,mirrored*unit)
                self.assertAlmostEqual(rooms['separate']+need,separate*unit)


if __name__=='__main__':
    unittest.main()
