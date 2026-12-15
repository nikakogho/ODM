"""Independent checks of the standing envelope and its archived controls."""
from itertools import product
from math import cos, hypot, sin
import unittest

from scripts import nine_raised_balance as prior, nine_sweep_balance as study
from scripts.nine_depth_stance import Frame


SHAPES = ('short','middle','tall')


class Synthetic(unittest.TestCase):
    frame = Frame(angle=.068, leg=-.018, frame_moment=.106, carried_above=20.01,
                  box_mass=19.81, y=4.276, z=-.625, gravity=9.80665,
                  spring=300., limit=.349, gear=30.511495584, fraction=.55)

    def test_endpoints_match_point_solver(self):
        yr,zr = (120,210),(175,245)
        corners = study.certify(self.frame,1650,155,3.65,yr,zr)
        self.assertCountEqual([(c['kg'],c['yMm'],c['zMm']) for c in corners],
                              product((60,120),yr,zr))
        for c in corners:
            r = prior.solve(self.frame,c['kg'],1650,155,3.65,c['yMm']/1000,c['zMm']/1000)
            self.assertEqual(c['status'],r['status'])
            for key in ('heelMm','frontMm'):
                self.assertAlmostEqual(c[key],r[key],places=9)
        # Interior checks complement the endpoint argument across all three axes.
        bound = min(c['heelResidualKgM'] for c in corners)*500/(120+self.frame.gear)
        self.assertGreater(bound,0)
        for kg,y,z in product((61,75,98,119),(135,165,200),(180,210,239)):
            r = prior.solve(self.frame,kg,1650,155,3.65,y/1000,z/1000)
            self.assertEqual(r['status'],'ok')
            self.assertGreater(r['heelMm'],bound)

    def test_keep_failed_corners(self):
        corners = study.certify(self.frame,1550,170,3.65,(120,210),(15,245))
        failed = [c for c in corners if not c['certified']]
        self.assertEqual(len(failed),2)
        for c in failed:
            self.assertEqual((c['kg'],c['zMm'],c['status']),(60,15,'heel'))
            self.assertLess(c['heelResidualKgM'],0)

    def test_reject_bad_bounds(self):
        for yr,zr in [((210,120),(175,245)),((120,210),(245,175)),
                      ((120,float('nan')),(175,245)),((120,210),(175,float('inf')))]:
            with self.assertRaises(ValueError):
                study.certify(self.frame,1650,155,3.65,yr,zr)


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.chest = study.read(prior.OUTPUT)

    def test_grid_and_provenance(self):
        d = self.data
        self.assertEqual(d['sources'],study.sources())
        for key in ('reserveKg','residualKg'):
            self.assertEqual(d[key],self.chest[key])
        for key in ('physicalFit','loadedMotion'):
            self.assertIsNone(d[key])
        self.assertEqual(d['wearerKg'],[60,120])
        field = study.read('project/nine-sweep-map.json')
        self.assertEqual((field['offsets'],field['dims']),([-8,-6,0],[16,12,8]))
        origins = {r['shape']:r['originMm'] for r in field['rows']}
        step = field['stepMm']
        self.assertAlmostEqual((6*step)**3/1e6,self.chest['reserveL'])
        for r in self.chest['rows']:
            x,y,z = origins[r['shape']]
            self.assertEqual(x,0)
            self.assertAlmostEqual(y,r['yMm'])
            self.assertAlmostEqual(z+3*step,r['zMm'])
        self.assertCountEqual([(r['shape'],r['pack'],r['frameShape'],r['frameKg'])
                               for r in d['rows']],
                              product(SHAPES,('nominal','allowance'),SHAPES,(60,90,120)))
        for row in d['rows']:
            _,y,z = origins[row['shape']]
            self.assertEqual(row['yRangeMm'],[y-6*step,y+6*step])
            self.assertEqual(row['zRangeMm'],[z,z+8*step])
            self.assertCountEqual([(c['kg'],c['yMm'],c['zMm']) for c in row['corners']],
                                  product((60,120),row['yRangeMm'],row['zRangeMm']))

    def test_support_inverts_to_equilibrium_from_chest(self):
        models = {(r['profile'],r['model']['kg']):r['model']
                  for r in study.read('project/posture-path.json')['cases']}
        controls = {(r['shape'],r['pack'],r['kg'],f['frameShape'],f['frameKg']):(r,f)
                    for r in self.chest['rows'] for f in r['frames']}
        reserve = self.data['reserveKg']
        for row in self.data['rows']:
            idx = (row['frameShape'],row['frameKg'])
            model = models[idx]
            k = model['spring']/model['gravity']
            h = row['statureMm']
            for c in row['corners']:
                r,f = controls[row['shape'],row['pack'],c['kg'],*idx]
                for key in ('statureMm','gearKg','planeMm'):
                    self.assertEqual(row[key],r[key])
                # Move only the reserve from the archived chest centre. Infer
                # pitch from the support offset without running the root solver.
                y = f['yKgM'] + reserve*(c['yMm']-r['yMm'])/1000
                z = f['zKgM'] + reserve*(c['zMm']-r['zMm'])/1000
                self.assertAlmostEqual(c['normSlackKgM'],k-hypot(y,z))
                self.assertGreater(c['normSlackKgM'],0)
                self.assertGreater(c['residualLo'],0)
                self.assertLess(c['residualHi'],0)
                total = row['gearKg']+c['kg']
                upper = total*(c['heelMm']-25*h/640)/1000-f['lowerKgM']
                angle = model['flat'] + upper/k
                self.assertLess(abs(angle-model['flat']),model['limit'])
                self.assertAlmostEqual(upper,y*sin(angle)+z*cos(angle),places=9)
                self.assertAlmostEqual(c['frontMm']+c['heelMm'],80*h/640)
                # Reconstruct the root at heel contact, allowing 1e-8 mm
                # numerical clearance. The first moment is in kg m.
                target = upper - (c['heelMm']-1e-8)*total/1000
                boundary = model['flat']+target/k
                self.assertLessEqual(abs(boundary),.5)
                error = y*sin(boundary)+z*cos(boundary)-target
                self.assertAlmostEqual(error,c['heelResidualKgM'],places=9)
                self.assertAlmostEqual(c['frontBoundMm'],c['frontMm']-
                                       1000*(k*model['limit']-upper)/total)
                self.assertGreater(c['frontBoundMm'],0)
                self.assertGreater(c['heelMm'],row['heelBoundMm'])
                self.assertTrue(c['certified'])
            self.assertTrue(row['allClear'])
            minimum = min(c['heelResidualKgM'] for c in row['corners'])
            self.assertGreater(minimum,0)
            self.assertAlmostEqual(row['heelBoundMm']*(120+row['gearKg']),500*minimum)
        self.assertTrue(self.data['allClear'])


if __name__=='__main__':
    unittest.main()
