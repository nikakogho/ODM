"""Independent point distributions and mirrored inertia checks for both regions."""
from hashlib import sha256
from itertools import product
from pathlib import Path
import unittest

import numpy as np

from scripts import nine_upper_tensor as study


MOMENTS = dict(centred=0.,nominal=65.8,reflected=-65.8,minimum=-34.2,maximum=165.8,cancelled=0.)


def distribution(layout,boxes,upper,plane,case):
    masses = [v['kg'] for v in boxes]
    positions = [v['centre'].copy() for v in layout]
    # The electronics stay in the first row. In the revised drawing a
    # 150 mm brake row plus gap moves the power/drive row up by 153 mm.
    for j in range(4,9):
        positions[j][1] += 153. if j<=6 else -155.4
        positions[j][2] += 10.
    if case=='centred':
        masses[2] = masses[3] = 1.
    elif case=='reflected':
        masses[2],masses[3] = masses[3],masses[2]
    elif isinstance(case,tuple):
        for j,dx in zip((2,3),case,strict=True):
            positions[j][0] += dx
    elif case in ('minimum','maximum','cancelled'):
        for j in (2,3):
            positions[j][0] += dict(minimum=-50.,maximum=50.,cancelled=-32.9)[case]
    for pos in positions:
        pos[2] -= plane
    masses.append(upper-sum(masses))
    positions.append([0.,280.,0.])
    xyz = np.array(positions)/1000
    centre = np.average(xyz,axis=0,weights=masses)
    # Each term is the kinetic contribution of one rotating point around
    # the combined COM. No parallel-axis correction is needed afterwards.
    v = [np.cross(unit,xyz-centre) for unit in np.eye(3)]
    tensor = np.array([[sum(np.sum(a*b,axis=1)*masses) for b in v] for a in v])
    return centre,tensor


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.rows = cls.data['rows']
        cls.native = {(v['kg'],v['dt']):v['trial']
                      for v in study.read('project/nine-region-motion.json')['rows']}
        cls.lower = {(v['kg'],v['dt'],v['cellsPerSide']):v
                     for v in study.read('project/nine-region-tensor.json')['rows']}
        cls.boxes = study.read('project/nine-bias-bounds.json')['boxes']
        cls.layout = study.read('project/nine-boxes.json')['layouts']['flat']['items']

    def test_inputs_and_grid(self):
        pins = self.data['sources']
        self.assertEqual(pins,study.sources())
        self.assertEqual(self.data,study.report())
        for key in ('measuredTensor','dynamics'):
            self.assertIsNone(self.data[key])
        root = Path(__file__).resolve().parents[1]
        for key,value in pins.items():
            self.assertEqual(sha256((root/key).read_bytes()).hexdigest(),value)
        self.assertCountEqual([(r['kg'],r['dt'],r['cellsPerSide'],r['case']) for r in self.rows],
                              product((60,120),(.00025,.0005),(881,725),MOMENTS))

    def test_mass_and_cross_terms(self):
        for r in self.rows:
            k = r['kg'],r['dt']
            lower = self.lower[*k,r['cellsPerSide']]
            trial = self.native[k]
            b = trial['body']
            self.assertEqual((trial['order'],trial['stepMm']),('LBD',10))
            self.assertAlmostEqual(r['lowerKg'],lower['lowerKg'])
            self.assertAlmostEqual(r['upperKg'],b['upperKg'])
            self.assertAlmostEqual(r['lowerKg']+r['upperKg'],b['totalKg'])
            np.testing.assert_allclose(r['lowerLocalM'],lower['lowerLocalM'],atol=1e-11,rtol=0)
            np.testing.assert_allclose(r['lowerKgM2'],lower['localKgM2'],atol=1e-11,rtol=0)
            args = (self.layout,self.boxes,b['upperKg'],trial['planeMm'])
            original,base = distribution(*args,'centred')
            np.testing.assert_allclose(original,b['upperCentre'],atol=1e-11,rtol=0)
            centre,points = distribution(*args,r['case'])
            intrinsic = b['upperInertia']-np.diag(base)
            expected = points+np.diag(intrinsic)
            np.testing.assert_allclose(centre,r['upperLocalM'],atol=1e-11,rtol=0)
            np.testing.assert_allclose(expected,r['upperKgM2'],atol=1e-10,rtol=0)
            self.assertAlmostEqual(r['momentKgMm'],MOMENTS[r['case']],places=9)
            self.assertAlmostEqual(1000*b['upperKg']*centre[0],r['momentKgMm'],places=9)
            self.assertAlmostEqual(expected[0,0],b['upperInertia'][0],places=10)
            expected[1,2] = expected[2,1] = 0.
            np.testing.assert_allclose(expected,r['upperZeroYzKgM2'],atol=1e-10,rtol=0)

    def test_positive_principal_moments_and_triangle(self):
        for r,key in product(self.rows,('lowerKgM2','upperKgM2','upperZeroYzKgM2')):
            J = np.array(r[key])
            np.testing.assert_allclose(J,J.T,atol=1e-12,rtol=0)
            a,b,c = np.linalg.eigvalsh(J)
            self.assertGreater(a,0)
            self.assertLessEqual(c,a+b)
            if key!='lowerKgM2':
                field = 'principalKgM2' if key=='upperKgM2' else 'zeroYzPrincipalKgM2'
                np.testing.assert_allclose(r[field],[a,b,c],atol=1e-10,rtol=0)

    def test_limits_include_opposite_electronics_shifts(self):
        self.assertCountEqual([(r['kg'],r['dt']) for r in self.data['limits']],self.native.keys())
        for r in self.data['limits']:
            trial = self.native[r['kg'],r['dt']]
            b = trial['body']
            args = self.layout,self.boxes,b['upperKg'],trial['planeMm']
            _,base = distribution(*args,'centred')
            intrinsic = np.diag(b['upperInertia']-np.diag(base))
            self.assertAlmostEqual(r['remainingKg'],b['upperKg']-sum(p['kg'] for p in self.boxes))
            self.assertAlmostEqual(r['yzKgM2'],base[1,2],places=10)
            np.testing.assert_allclose(r['residualDiagonalKgM2'],np.diag(intrinsic),
                                       atol=1e-10,rtol=0)
            for residual in (intrinsic,np.diag(b['upperInertia'])-base):
                a,y,z = np.linalg.eigvalsh(residual)
                self.assertGreater(a,0)
                self.assertLessEqual(z,a+y)
            cases = [distribution(*args,offsets)[1]+intrinsic
                     for offsets in product((-50.,0.,50.),repeat=2)]
            for key,values in [('diagonalKgM2',[np.diag(J) for J in cases]),
                               ('xyKgM2',[J[0,1] for J in cases]),
                               ('xzKgM2',[J[0,2] for J in cases])]:
                limits = [np.min(values,axis=0),np.max(values,axis=0)]
                np.testing.assert_allclose(r[key],limits,atol=1e-10,rtol=0)

    def test_signed_reflection_and_two_zero_moment_cases(self):
        variants = {(r['kg'],r['dt'],r['cellsPerSide'],r['case']):r for r in self.rows}
        flip = np.diag([-1,1,1])
        for k in self.lower:
            nominal = variants[*k,'nominal']
            reflected = variants[*k,'reflected']
            np.testing.assert_allclose(flip@nominal['upperLocalM'],reflected['upperLocalM'],
                                       atol=1e-12,rtol=0)
            for field in ('upperKgM2','upperZeroYzKgM2'):
                np.testing.assert_allclose(flip@nominal[field]@flip,reflected[field],atol=1e-11,rtol=0)
            # Equal first moments do not guarantee equal second moments.
            centred = variants[*k,'centred']
            cancelled = variants[*k,'cancelled']
            np.testing.assert_allclose(centred['upperLocalM'],cancelled['upperLocalM'],atol=1e-12,rtol=0)
            self.assertLess(cancelled['upperKgM2'][1][1],centred['upperKgM2'][1][1])


if __name__=='__main__':
    unittest.main()
