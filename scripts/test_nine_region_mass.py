"""Independent geometric and mass checks for a mirrored region of whole cells."""
from dataclasses import dataclass
from hashlib import sha256
from itertools import product
from math import ceil, cos, dist, fsum, sin, sqrt
from pathlib import Path
import unittest

from scripts import nine_region_mass as study


def quadrature(data):
    # Equal weights at the two Gauss points on each axis integrate y, z,
    # y² and z² exactly. Lateral reflection does not change these moments.
    h = data['stepMm']
    _,oy,oz = [v+h*f for v,f in zip(data['originMm'],data['offsets'],strict=True)]
    nodes = (.5-.5/sqrt(3),.5+.5/sqrt(3))
    return [(oy+h*(j+dy),oz+h*(k+dz))
            for _,j,k in data['cells'] for dy,dz in product(nodes,repeat=2)]


def mean(v):
    return fsum(v)/len(v)


def assert_geometry(test,data,region):
    points = quadrature(data)
    centre = [mean(column) for column in zip(*points)]
    test.assertAlmostEqual(region['perSideL'],len(data['cells'])*data['stepMm']**3/1e6)
    for actual,target in zip(region['centreMm'],centre,strict=True):
        test.assertAlmostEqual(actual,target,places=9)
    spread = mean([dist(p,centre)**2 for p in points])/1e6
    test.assertAlmostEqual(region['spreadM2'],spread,places=12)


class Geometry(unittest.TestCase):
    def evaluate(self,cells):
        data = dict(dims=[48,24,24],offsets=[-24,-12,-12],stepMm=10.,
                    originMm=[0.,-310.,-20.],cells=cells)
        region = study.geometry(data)
        assert_geometry(self,data,region)
        return region

    def test_single_cube_and_lateral_extension(self):
        one = self.evaluate([[0,12,12]])
        many = self.evaluate([[i,12,12] for i in range(8)])
        self.assertAlmostEqual(one['perSideL'],.001)
        self.assertAlmostEqual(many['perSideL'],.008)
        for region in (one,many):
            self.assertAlmostEqual(region['centreMm'][0],-305.)
            self.assertAlmostEqual(region['centreMm'][1],-15.)
            self.assertAlmostEqual(region['spreadM2'],.01**2/6,places=12)

    def test_full_prism_and_uneven_columns(self):
        prism = [list(v) for v in product(range(2),range(3),range(5))]
        full = self.evaluate(prism)
        self.assertAlmostEqual(full['spreadM2'],(.03**2+.05**2)/12,places=12)
        cut = self.evaluate(prism[:-4])
        self.assertNotEqual(full['centreMm'],cut['centreMm'])
        self.assertLess(cut['centreMm'][0],full['centreMm'][0])
        self.assertLess(cut['centreMm'][1],full['centreMm'][1])

    def test_reject_duplicate_empty_and_invalid_cells(self):
        for cells in ([],[[1,2,3],[1,2,3]],[[24,0,1]],[[0,-1,2]],[[0,0,24]],[[0,0,1.5]]):
            with self.assertRaises(ValueError):
                self.evaluate(cells)

    def test_centred_cube_adds_only_spread_to_pitch(self):
        @dataclass(frozen=True)
        class Model:
            kg: float = 60.
            gearKg: float = 20.
            upperMass: float = 40.
            lower: tuple = (.305,.015)
            eye: tuple = (.61,.03)
            tips: tuple = ((.02,.48),(.77,.43))
            flat: float = 0.

        cfg = dict(body=dict(lower_radius_gyration_m=[.3,.4,.5]),
                   equipment=dict(lower_fraction=.4),
                   geometry={k+'_eye_lower_local_m':[x,.61,.03]
                             for k,x in (('left',-.1),('right',.1))})
        m = Model()
        p = dict(lowerKg=40.,storedKg=.4,preMm=[-305.,-15.])
        region = self.evaluate([[1,12,12]])
        for added in (0.,1.47):
            (updated,new,tips),v = study.properties((cfg,m,m.tips),p,region,added)
            self.assertAlmostEqual(v['pitchKgM2'],40*.3**2+(.4+added)*.01**2/6,places=12)
            for delta in v['shiftMm']:
                self.assertAlmostEqual(delta,0.,places=10)
            self.assertAlmostEqual(new.gearKg,20.+added)
            self.assertAlmostEqual(updated['equipment']['lower_fraction']*new.gearKg,8.+added)
            self.assertAlmostEqual(cfg['equipment']['lower_fraction'],.4)


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.region = study.read('project/nine-region.json')
        cls.points = quadrature(cls.region)
        cls.models = {(v['profile'],v['kg']):v['model']
                      for v in study.read('project/posture-path.json')['cases']}
        cls.runs = {}
        for shape,name in [('short','short-stock'),('tall','stock-motion')]:
            motion = study.read('project/nine-'+name+'.json')
            for r in motion['rows']:
                cls.runs[shape,r['kg'],r['dt']] = (r,motion['static'])

    def test_pins_and_mirrored_region(self):
        pins = self.data['sources']
        root = Path(__file__).resolve().parents[1]
        for name in ('scripts/nine_region_mass.py','project/nine-region.json',
                     'project/nine-stock-scope.json','project/nine-enclosure-mass.json',
                     'project/nine-short-stock.json','project/nine-stock-motion.json'):
            self.assertEqual(pins[name],sha256((root/name).read_bytes()).hexdigest())
        self.assertEqual(pins,study.sources())
        data = self.region
        ref = study.read('project/nine-band-pair.json')
        for k in ('dims','offsets','stepMm','originMm'):
            self.assertEqual(data[k],ref[k])
        cells = set(map(tuple,data['cells']))
        self.assertEqual(len(cells),len(data['cells']))
        self.assertEqual(self.data['region']['cellsPerSide'],len(cells))
        nx,ny,nz = data['dims']
        for x,y,z in cells:
            self.assertTrue(0<=x<nx//2 and 0<=y<ny and 0<=z<nz)
        assert_geometry(self,data,self.data['region'])

    def test_mass_grid_preserves_recorded_inputs(self):
        self.assertEqual(self.data['controls'],[self.runs[shape,kg,.00025][1]
                                                for shape,kg in [('short',60),('tall',120)]])
        demands = {r['basis']:r for r in study.read('project/nine-free-shape.json')['comparisons']
                   if r['carriedM']==10}
        masses = []
        self.assertCountEqual([r['addedKg'] for r in self.data['matches']],[.93,1.47])
        for r in self.data['matches']:
            need = demands[r['basis']]['perSideL']
            count = ceil(need*1e6/self.region['stepMm']**3)
            self.assertEqual(r['cellsPerSide'],count)
            self.assertEqual(r['within'],count<=len(self.region['cells']))
            if r['within']:
                masses.append(r['addedKg'])
        self.assertCountEqual(masses,self.data['eligible'])
        expected = [(*k,mass) for k,mass in product(self.runs,masses)]
        self.assertCountEqual([(r['shape'],r['kg'],r['dt'],r['addedKg']) for r in self.data['rows']],
                              expected)
        for r in self.data['rows']:
            run,_ = self.runs[r['shape'],r['kg'],r['dt']]
            self.assertEqual(r['rawHash'],run['rawHash'])
            self.assertAlmostEqual(r['gearKg'],run['gearKg']+r['addedKg'])
            for key in ('lowerKg','totalKg'):
                self.assertAlmostEqual(r[key],run['body'][key]+r['addedKg'])
            self.assertAlmostEqual(r['totalKg'],r['kg']+r['gearKg'])
            active = 2*run['reading']['paidMm']/1000
            self.assertAlmostEqual(r['storedKg'],(10-active)*.082,places=11)
            self.assertAlmostEqual(r['activeKg']+r['storedKg'],.82,places=12)
            self.assertEqual(r['static']['kg'],r['kg'])
            self.assertAlmostEqual(r['static']['lowerKg'],r['lowerKg'])
            self.assertAlmostEqual(r['static']['upperKg'],run['body']['upperKg'],places=10)
            if r['static']['stop'] is None:
                self.assertEqual(r['static']['reverse']['lineShare'],.995)
                self.assertIsNone(r['static']['reverse']['targetStop'])
                self.assertAlmostEqual(r['static']['referenceM'],r['static']['reverse']['paidMm']/1000)
        for k in ('actualPacking','physicalFit','installedKg','loadedMotion'):
            self.assertIsNone(self.data[k])

    def test_integrate_cell_moments_about_fixed_joint(self):
        positions = self.points
        cy,cz = [mean(values) for values in zip(*positions)]
        radius2 = mean([y*y+z*z for y,z in positions])/1e6
        for r in self.data['rows']:
            idx = r['shape'],r['kg']
            run,static = self.runs[*idx,r['dt']]
            model = self.models[idx]
            a = model['flat']
            body = run['body']

            def relative(v):
                y,z = v[-2:]
                return -1000*(y*cos(a)-z*sin(a)),-1000*(y*sin(a)+z*cos(a))

            # The stored point is located before the frame mass transfer.
            # Use the post-transfer centre for the original lower inertia.
            pre = relative(model['lower'])
            base = relative(body['lowerCentre'])
            moved = r['storedKg']
            combined = moved+r['addedKg']
            M = body['lowerKg']
            after = []
            for j,(target,key) in enumerate(zip((cy,cz),('heightKgM','depthKgM'))):
                self.assertAlmostEqual(r['preMm'][j],pre[j])
                delta = combined*target-moved*pre[j]
                self.assertAlmostEqual(r[key],delta/1000,places=10)
                after.append((M*base[j]+delta)/(M+r['addedKg']))
                self.assertAlmostEqual(r['lowerMm'][j],after[j],places=9)
            hinge = body['lowerInertia'][0] + M*sum(t*t for t in base)/1e6
            hinge += combined*radius2-moved*sum(t*t for t in pre)/1e6
            inertia = hinge-r['lowerKg']*sum(t*t for t in after)/1e6
            self.assertAlmostEqual(r['pitchKgM2'],inertia,places=10)
            self.assertAlmostEqual(r['spreadKgM2'],combined*(radius2-(cy*cy+cz*cz)/1e6),places=10)
            edge = model['sole'][0][1]*1000
            before = (static['heelMm']+edge)*body['totalKg']
            support = (before+1000*r['depthKgM'])/r['totalKg']
            self.assertAlmostEqual(r['static']['heelMm'],support-edge,places=8)


if __name__=='__main__':
    unittest.main()
