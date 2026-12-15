"""Offline checks for dual plate sensitivities. No raw survey data required."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import unittest

from scripts import nine_thermal as study
from scripts.nine_depth_stance import Frame
from scripts.nine_rows import geometry


class PlateStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)

    def test_archive_and_unknowns(self):
        self.assertEqual(self.data['sources'], study.sources())
        root = Path(__file__).resolve().parents[1]
        for path in ('project/nine-hip-joint.json', 'project/joint-inputs.json',
                     'project/nine-cost-room.json', study.SPEC):
            self.assertEqual(self.data['sources'][path], sha256((root/path).read_bytes()).hexdigest())
        for key in ('coolingRequired','physicalFit','loadedMotion','completeProjectUsd'):
            self.assertIsNone(self.data[key])

    def test_reference_pair_slopes(self):
        reference = study.read('project/joint-inputs.json')['actuator']['plateCases']
        values = self.data['plates']
        fields = ('widthMm','heightMm','ratedNm')
        self.assertCountEqual([tuple(p[k] for k in fields) for p in values],
                              [tuple(p[k] for k in fields) for p in reference])
        for p in values:
            for key in ('thicknessMm','plateKg','priceUsd'):
                self.assertIsNone(p[key])
            # Two rectangles, with face area in m² and thickness in m.
            area = (p['widthMm']/1000)*(p['heightMm']/1000)
            for slope,density in zip(p['pairKgPerMm'],(2680,2810),strict=True):
                self.assertAlmostEqual(slope, 2*area*.001*density, places=8)

    def test_substitute_drive_pair_in_existing_budget(self):
        price = self.data['price']
        self.assertEqual(price['unitUsd'],255)
        self.assertEqual(price['pairUsd'],2*price['unitUsd'])
        self.assertEqual(price['deltaUsd'],151.66)
        earlier = study.read('project/nine-cost-room.json')
        for key,count in [('custom',0),('twoAndMeasurement',2)]:
            old, = [r for r in earlier['rows'] if r['drive']=='replacement'
                    and r['rope']=='regular' and r['count']==count]
            prior = old['withMeasurement'] if count else old
            increase = 51000-round(old['driveUsd']*100)
            self.assertEqual(increase/100,price['deltaUsd'])
            new = round(prior['listedNewUsd']*100)+increase
            total = new+41629
            self.assertEqual(price[key]['listedWithPaidUsd'],total/100)
            self.assertEqual(price[key]['stretchRoomUsd'],(300000-total)/100)
            self.assertEqual(price[key]['listedNewUsd'],new/100)
            self.assertEqual(price[key]['preferredRoomUsd'],(200000-total)/100)

    def test_translation_once_per_pair(self):
        drives = [p for p in geometry('LBD',10) if p['key']=='drive']
        self.assertEqual(len(drives),2)
        self.assertEqual(self.data['centreMm'],[d['centre'] for d in drives])
        y,z = (sum(d['centre'][i] for d in drives)/2000 for i in (1,2))
        self.assertAlmostEqual(y,.336)
        self.assertAlmostEqual(z,-.018)
        base = Frame(angle=.1, leg=-.015, frame_moment=.2, carried_above=20, box_mass=19.8,
                     y=4., z=-.5, gravity=9.81, spring=300., limit=.4, gear=30.51, fraction=.4)
        self.assertEqual(study.add(base,0.,y,z), base)
        with self.assertRaises(ValueError):
            study.add(base,-.1,y,z)
        extra = .5
        moved = study.add(base,extra,y,z)
        self.assertEqual(moved, replace(base, carried_above=20.5, box_mass=20.3,
                                      gear=base.gear+extra, y=base.y+extra*y, z=base.z+extra*z))
        for plane in (.155,.160):
            before = base.z-base.box_mass*plane
            after = moved.z-moved.box_mass*plane
            self.assertAlmostEqual(after-before, sum(extra/2*(d['centre'][2]/1000-plane)
                                                     for d in drives))

    def test_joint_counts_and_nesting(self):
        prior = study.read('project/nine-hip-joint.json')
        masks = [r for r in prior['rows'] if r['variant']=='bow']
        self.assertEqual((prior['drawings'],prior['stepMm'],prior['wearerKg']), (128,10,[60,120]))
        self.assertEqual((self.data['drawings'],self.data['wearerKg']), (128,[60,120]))
        self.assertEqual(self.data['geometryClear'], sum(r['geometryClear'] for r in masks))
        self.assertEqual(self.data['geometryClear'],116)
        rows = sorted(self.data['rows'],key=lambda r:r['extraKg'])
        self.assertEqual([r['extraKg'] for r in rows], [0,.05,.1,.2,.5,1.])
        # Independent endpoint bracketing on the same 128 drawings and nine
        # frames. The full interval checks in the generator must still pass.
        for pack,counts in [('nominal',[115,115,115,114,112,109]),
                            ('allowance',[108,108,107,106,105,97]),
                            ('both',[108,108,107,106,105,97])]:
            self.assertEqual(rows[0][pack], sum(r['cases'][pack]['allClear'] for r in masks))
            self.assertEqual([r[pack] for r in rows], counts)
        for r in rows:
            self.assertEqual((r['lost'],r['gained']), (108-r['both'],0))
            self.assertLessEqual(r['both'],min(r['nominal'],r['allowance']))
            self.assertGreaterEqual(r['both'],r['nominal']+r['allowance']-self.data['geometryClear'])


if __name__=='__main__':
    unittest.main()
