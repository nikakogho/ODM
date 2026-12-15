"""Offline checks on the published profile join. No survey, motion or mesh replay."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
REPORTS = ('nine-row', 'nine-row-heavy', 'nine-tall')


def read(name):
    return json.loads((ROOT / 'project' / (name+'.json')).read_bytes())


class ProfileLink(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read('nine-profile-link')
        cls.profiles = cls.data['profiles']
        cls.matrix = read('nine-return-matrix')

    def test_pinned_inputs(self):
        pins = self.data['sources']
        self.assertTrue({'scripts/nine_profile_link.py', 'project/rig-profiles.json',
                         'project/nine-return-matrix.json',
                         *(f'project/{name}-gap.json' for name in REPORTS)} <= pins.keys())
        for name,digest in pins.items():
            self.assertEqual(sha256((ROOT/name).read_bytes()).hexdigest(),digest,name)

    def test_named_drawings_and_one_placement(self):
        bodies = {r['id']:r for r in read('rig-profiles')['profiles']}
        planes = read('nine-boxes')['planesMm']
        self.assertEqual([p['shape'] for p in self.profiles],['short','middle','tall'])
        for p in self.profiles:
            name = p['shape']
            self.assertEqual(p['statureMm'],bodies[name]['stature'])
            self.assertEqual(p['planeMm'],planes[name]+10)
            for kind in ('gear','harness'):
                labels = p['geometry'][kind]
                self.assertIsInstance(labels,list)
                self.assertTrue(all(isinstance(s,str) and s.strip() for s in labels))
                self.assertEqual(len(labels),len(set(labels)))
            limits = p['minimumKg']
            bounds = [limits[key] for key in ('nominal','allowance')]
            for kg in bounds:
                if kg is not None:
                    self.assertTrue(60 <= kg <= 120)
                    self.assertAlmostEqual(kg*10,round(kg*10))
            self.assertEqual(limits['both'],None if None in bounds else max(bounds))

    def test_scope_and_standing_sensitivity(self):
        d = self.data
        self.assertEqual((d['poses'],d['variant'],d['order'],d['stepMm']),(51,'right','LBD',10))
        for k in ('loadedSurfaceClearance','donningValidated','physicalFit','pricedDrive'):
            self.assertIsNone(d[k])
        for p in self.profiles:
            self.assertEqual(p['geometry'],{'gear':[],'harness':[]})
            self.assertEqual(p['minimumKg'],dict(nominal=60,allowance=60,both=60))
            self.assertEqual(p['forwardBothKg'],60.1 if p['shape']=='short' else 60)

    def test_exact_run_set(self):
        middle = self.profiles[1]
        self.assertEqual(middle['runs'],[])
        keys = [(p['shape'],r['kg'],r['stepMs']) for p in self.profiles for r in p['runs']]
        self.assertCountEqual(keys,product(('short','tall'),(60,120),(.25,.5)))

    def test_raw_record_identity_and_combined_result(self):
        # The matrix also includes an intentionally different tall return.
        # Join the original recordings through the matrix's motion hashes.
        checked = []
        for name in REPORTS:
            gap, motion = read(name+'-gap'), read(name+'-motion')
            path = 'project/'+name+'-motion.json'
            self.assertEqual(self.matrix['sources'][path],sha256((ROOT/path).read_bytes()).hexdigest())
            self.assertEqual(gap['shape'],motion['shape'])
            p, = [p for p in self.profiles if p['shape']==gap['shape']]
            for g in gap['rows']:
                if g['case']!='revised':
                    continue
                kg, step = g.get('kg',gap.get('kg')),g['dt']*1000
                checked.append((p['shape'],kg,step))
                observed, = [r for r in motion['rows'] if r['rawHash']==g['rawHash']]
                self.assertEqual(observed.get('kg',motion.get('kg')),kg)
                self.assertEqual((observed['case'],observed['dt']),('revised',g['dt']))
                for record in (g,observed):
                    self.assertEqual((record['order'],record['stepMm'],record['planeMm']),
                                     ('LBD',10,p['planeMm']))
                reference, = [m for m in self.matrix['rows'] if not m['diagnostic']
                              and (m['shape'],m['kg'],m['stepMs'])==(p['shape'],kg,step)]
                result, = [r for r in p['runs'] if (r['kg'],r['stepMs'])==(kg,step)]
                self.assertEqual(reference['gearKg'],gap['gearKg'])
                self.assertEqual(reference['gearKg'],observed['gearKg'])
                self.assertEqual(g['endS'],observed['summary']['endS'])
                self.assertEqual(g['endS'],reference['endS'])
                self.assertEqual(observed['summary']['freeMs'],reference['freeMs'])
                self.assertEqual(result['recording'],g['rawHash'])
                for k,v in reference.items():
                    self.assertEqual(result[k],v)
                self.assertGreater(result['freeMs'],0)
                space = g['lowerMm']-gap['radiusMm']
                self.assertAlmostEqual(result['frameGapMm'],space)
                minimum = p['minimumKg']['nominal']
                passed = (not p['geometry']['gear'] and not p['geometry']['harness']
                          and minimum is not None and minimum<=kg and space>0
                          and g['stage']=='complete' and reference['endS']==24
                          and reference['minWallN'] is not None and reference['minWallN']>0
                          and reference['minFloorPercent'] is not None and reference['minFloorPercent']>0)
                self.assertIs(result['combined'],passed)
        self.assertCountEqual(checked,product(('short','tall'),(60,120),(.25,.5)))

    def test_rejected_tall_return_has_no_final_wall_measurement(self):
        tall = self.profiles[-1]
        for r in tall['runs']:
            if r['kg']==120:
                self.assertEqual(r['endS'],22)
                self.assertIsNone(r['minWallN'])
                self.assertIs(r['combined'],False)
        diagnostic = [m for m in self.matrix['rows'] if m['diagnostic']]
        self.assertEqual(len(diagnostic),2)
        for r in diagnostic:
            self.assertEqual((r['shape'],r['kg'],r['endS'],r['minWallN']),('tall',120,24,0))


if __name__=='__main__':
    unittest.main()
