"""Independent fixed-setting checks with synthetic drawings and published totals."""
from hashlib import sha256
from itertools import combinations, product
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from scripts import nine_donning_range as study


ROOT = Path(__file__).resolve().parents[1]


class Synthetic(unittest.TestCase):
    def compare(self,planes,gear,floor,kept):
        data = study.summarize(planes,gear,floor,kept)
        candidates = sorted(set(planes))
        self.assertEqual([r['planeMm'] for r in data['fixed']],candidates)
        for name,indices in [('all',range(len(planes))),('matched',kept)]:
            values = [planes[i] for i in indices]
            span = data[name]
            self.assertEqual((span['n'],span['minMm'],span['maxMm'],span['spanMm'],span['distinct']),
                             (len(values),min(values),max(values),max(values)-min(values),len(set(values))))
        for row in data['fixed']:
            p = row['planeMm']
            missed = [(i not in gear[p],i not in floor[p]) for i in kept]
            self.assertEqual(row['gearMiss'],sum(g for g,f in missed))
            self.assertEqual(row['floorMiss'],sum(f for g,f in missed))
            self.assertEqual(row['bothMiss'],sum(g and f for g,f in missed))
            self.assertEqual(row['clear'],sum(not (g or f) for g,f in missed))

        # Score every subset directly by drawing, requiring the same setting
        # for both tests. Count drawings once even if several settings work.
        def count(settings):
            return sum(any(i in gear[p] and i in floor[p] for p in settings) for i in kept)

        singles = [(count([p]),p) for p in candidates]
        score,winner = min(singles,key=lambda r:(-r[0],r[1]))
        cover = next(choice for n in range(1,len(candidates)+1)
                     for choice in combinations(candidates,n) if count(choice)==len(kept))
        self.assertEqual(data['best'],dict(settings=[winner],clear=score))
        self.assertEqual(data['cover'],dict(settings=list(cover),clear=len(kept)))
        return data

    def test_interval_cover_beats_greedy(self):
        # The middle setting covers the most drawings, but taking it first
        # would still require both ends to reach the remaining two drawings.
        planes = [140,140,145,145,150,150,135,155]
        lo = [140,140,140,145,145,150,135,155]
        hi = [140,145,145,150,150,150,135,155]
        gear = {p:{i for i,v in enumerate(lo) if v<=p} for p in planes}
        floor = {p:{i for i,v in enumerate(hi) if v>=p} for p in planes}
        data = self.compare(planes,gear,floor,set(range(6)))
        self.assertEqual(data['best']['settings'],[145])
        self.assertEqual(data['cover']['settings'],[140,150])

    def test_ties_overlap_and_off_diagonal_failures(self):
        # All 2^6 assignments of the other settings for three drawings.
        planes = [155,145,150]
        ids = set(range(3))
        for bits in product((False,True),repeat=6):
            gear = {p:{i} for i,p in enumerate(planes)}
            floor = {p:{i} for i,p in enumerate(planes)}
            for (i,p),passes in zip(((i,p) for i in range(3) for p in planes if p!=planes[i]),
                                     bits,strict=True):
                if passes:
                    gear[p].add(i)
                    floor[p].add(i)
            self.compare(planes,gear,floor,ids)
        self.compare([150,150],{150:{0,1}},{150:{0,1}},{0,1})

    def test_reject_invalid_masks_and_missing_own_control(self):
        all_pass = {145:{0,1},150:{0,1}}
        for changed in ({145:{0,1}}, {145:{0,1},150:{0,1,2}}, {145:{1},150:{0,1}}):
            for gear,floor in ((changed,all_pass),(all_pass,changed)):
                with self.assertRaises(ValueError):
                    study.summarize([145,150],gear,floor,{0,1})
        with self.assertRaises(ValueError):
            study.summarize([145,150],all_pass,all_pass,{2})

    def test_equipment_requires_both_meshes(self):
        planes = [140,145,145]
        sample = [dict(profile={},planeMm=p) for p in planes]

        def flags(a,b):
            return [[dict(mm=140,clear=a),dict(mm=145,clear=b)]]

        rows = [dict(plane=p,minCos=1,**{'28':flags(True,True),'56':flags(True,True)})
                for p in planes]
        rows[0]['28'] = flags(True,False)
        rows[1]['56'] = flags(False,True)
        with patch.object(study.subprocess,'check_output',return_value=json.dumps(rows)):
            self.assertEqual(study.equipment(sample,[],planes),{140:{0,2},145:{1,2}})
        rows[2]['56'] = flags(True,False)
        with patch.object(study.subprocess,'check_output',return_value=json.dumps(rows)):
            with self.assertRaisesRegex(ValueError,'control'):
                study.equipment(sample,[],planes)

    def test_floors_match_original_and_require_full_interval(self):
        planes = [140,150]
        sample = [dict(planeMm=p) for p in planes]
        good,late,missing = (60,2.,2.),(60.1,-.1,2.),(None,-.5,1.)
        base = study.stance.base
        controls = ([None]*4, [list(range(9)) for _ in range(4)])
        def evaluate(rows,groups):
            self.assertEqual([len(group) for group in groups],[9]*4)
            self.assertEqual(rows[0]['planeMm'],rows[1]['planeMm'])
            return [good,late] if rows[0]['planeMm']==140 else [missing,good]
        with (patch.object(base.stance,'controls',return_value=controls),
              patch.object(base,'reframe',side_effect=lambda f,*args:f),
              patch.object(base,'evaluate',side_effect=evaluate)):
            self.assertEqual(study.floors(sample,planes,[good,good]),{140:{0},150:{1}})
            with self.assertRaisesRegex(ValueError,'control'):
                study.floors(sample,planes,[good,late])


class Published(unittest.TestCase):
    def test_cohort_and_evidence(self):
        data = study.read(study.OUTPUT)
        ref = json.loads((ROOT/'project/nine-holdout-joint.json').read_bytes())
        trimmed, = [r for r in ref['rows'] if r['case']=='trimmed']
        self.assertEqual((data['all']['n'],data['matched']['n']),
                         (ref['drawings'],trimmed['joint60']))
        self.assertEqual((ref['drawings'],trimmed['joint60']),(128,99))
        self.assertEqual(data['gearKg'],ref['gearKg'])
        self.assertEqual(data['wearerKg'],ref['wearerKg'])
        for key in ('newFullPass','physicalFit','adjustmentVerified'):
            self.assertIsNone(data[key])
        self.assertEqual(data['sources'],study.sources())
        for path,digest in data['sources'].items():
            self.assertEqual(sha256((ROOT/path).read_bytes()).hexdigest(),digest,path)

    def test_span_and_fixed_comparisons(self):
        data = study.read(study.OUTPUT)
        full,matched = data['all'],data['matched']
        self.assertEqual(full,dict(n=128,minMm=135,maxMm=195,spanMm=60,distinct=13))
        self.assertEqual(matched,dict(n=99,minMm=135,maxMm=185,spanMm=50,distinct=11))
        self.assertEqual(data['best'],dict(settings=[165],clear=90))
        self.assertEqual(data['cover'],dict(settings=[155,160,175],clear=99))
        rows = data['fixed']
        fixed = {r['planeMm']:r for r in rows}
        self.assertEqual(fixed[165],dict(planeMm=165,gearMiss=3,floorMiss=6,bothMiss=0,clear=90))
        self.assertEqual(fixed[195],dict(planeMm=195,gearMiss=0,floorMiss=95,bothMiss=0,clear=4))
        candidates = [r['planeMm'] for r in rows]
        self.assertEqual(candidates,sorted(set(candidates)))
        self.assertEqual(len(candidates),full['distinct'])
        self.assertTrue(all(p>0 and p%5==0 for p in candidates))
        self.assertEqual((candidates[0],candidates[-1]),(full['minMm'],full['maxMm']))
        for span in (full,matched):
            self.assertIn(span['minMm'],candidates)
            self.assertIn(span['maxMm'],candidates)
            self.assertEqual(span['spanMm'],span['maxMm']-span['minMm'])
            self.assertTrue(1<=span['distinct']<=min(len(candidates),span['spanMm']//5+1))
        n = matched['n']
        for r in rows:
            self.assertTrue(0<=r['bothMiss']<=min(r['gearMiss'],r['floorMiss']))
            self.assertEqual(r['clear'],n-r['gearMiss']-r['floorMiss']+r['bothMiss'])
            self.assertTrue(0<=r['clear']<=n)
        best = max(rows,key=lambda r:r['clear'])
        self.assertEqual(data['best'],dict(settings=[best['planeMm']],clear=best['clear']))
        cover = data['cover']
        self.assertEqual(cover['clear'],n)
        settings = cover['settings']
        self.assertEqual(settings,sorted(set(settings)))
        self.assertTrue(set(settings)<=set(candidates))
        self.assertLessEqual(len(settings),matched['distinct'])
        self.assertEqual(len(settings)==1,best['clear']==n)
        self.assertGreaterEqual(sum(r['clear'] for r in rows if r['planeMm'] in settings),n)


if __name__=='__main__':
    unittest.main()
