"""Independent geometry and stop checks on archived nested pairs."""
from hashlib import sha256
from math import ceil, fsum, prod
import unittest

from scripts import nine_band_inset as study
from scripts.test_nine_band_replay import Coverage


class Inset(Coverage):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.previous = study.read('project/nine-band-replay.json')
        cls.cases = {v['litres']:v for v in cls.data['cases']}

    def test_sources(self):
        self.assertEqual(self.data['sources'],study.sources())
        self.assertIn('project/nine-band-replay.json',self.data['sources'])
        for path,digest in self.data['sources'].items():
            self.assertEqual(sha256((study.ROOT/path).read_bytes()).hexdigest(),digest,path)

    def test_nested_geometry(self):
        self.assertCountEqual([v['litres'] for v in self.data['cases']],[1.4,1.3])
        for litres,case in self.cases.items():
            self.assertCountEqual(case['chosen'],('short','middle','tall'))
            for shape,pair in case['chosen'].items():
                larger = self.previous['chosen'][shape]
                self.assertEqual(len(pair),2)
                self.assertAlmostEqual(sum(8*prod(b['halfMm']) for b in pair),litres*1e6)
                for box,outer in zip(pair,larger,strict=True):
                    self.assertEqual(box['centerMm'],outer['centerMm'])
                    self.assertAlmostEqual(8*prod(box['halfMm']),litres*5e5)
                    for h,H in zip(box['halfMm'],outer['halfMm'],strict=True):
                        self.assertTrue(0<h<H)
                        self.assertAlmostEqual((h/H)**3,litres/self.previous['litres'],places=12)

    def test_control(self):
        previous = {r['shape']:r for r in self.previous['rows']}
        self.assertCountEqual([r['shape'] for r in self.data['control']],previous.keys())
        for row in self.data['control']:
            self.assertEqual(row['tested'],1)
            self.check_counts(row)
            self.assertEqual(self.check_events(row),row['shape']!='short')
            prior = previous[row['shape']]['events']
            self.assertEqual(row['events'],[dict(e,index=0) for e in prior])
            for e in prior:
                self.assertEqual((e['index'],e['clip'],e['frame']),(6765,'01_04',3817))
                self.assertEqual(e['common'],['L / L hand'])

    def test_first_two_frames(self):
        inherited = self.previous['testedFrames']-1
        tail = self.previous['omittedFrames']-inherited-1
        self.assertEqual((inherited,tail,self.previous['gridPoses']),(6765,405,741))
        self.assertEqual(self.data['inheritedFrames'],inherited)
        self.assertEqual(self.data['remainingUnchecked'],tail-1)
        self.assertEqual(self.data['gridUnchecked'],self.previous['gridPoses'])
        for key in ('actualPacking','physicalFit','loadedMotion'):
            self.assertIsNone(self.data[key])
        digests = set()
        for case in self.cases.values():
            self.assertTrue(case['stopped'])
            self.assertFalse(case['clear'])
            self.assertEqual([g['name'] for g in case['groups']],['failure','remaining'])
            for group in case['groups']:
                second = group['name']=='remaining'
                self.assertEqual((group['tested'],group['stop']),(1,second))
                self.assertCountEqual([r['shape'] for r in group['rows']],('short','middle','tall'))
                for row in group['rows']:
                    self.assertEqual(row['tested'],group['tested'])
                    self.check_counts(row)
                    hit = second and (row['shape']=='middle' or (row['shape']=='tall' and case['litres']==1.4))
                    self.assertEqual(self.check_events(row),hit)
                    if not hit:
                        self.assertEqual(row['events'],[])
                        continue
                    event, = row['events']
                    self.assertEqual((event['index'],event['clip'],event['frame']),(0,'01_04',3818))
                    self.assertEqual(event['common'],['L / L hand'])
                    self.assertEqual(event['gear'],[])
                    self.assertRegex(event['poseDigest'],r'^[0-9a-f]{64}$')
                    digests.add(event['poseDigest'])
        self.assertEqual(len(digests),1)

    def test_witness_survives_until_below_volume_estimate(self):
        case = self.cases[1.3]
        row, = [r for r in case['groups'][1]['rows'] if r['shape']=='middle']
        event, = row['events']
        depth = [event[k]['hits']['L / L hand'] for k in ('coarse','fine')]
        self.assertEqual(depth,[.134009,.134009])
        left,right = case['chosen']['middle']
        self.assertEqual((self.data['boundShape'],self.data['boundFrame']),('middle',3818))
        self.assertEqual(self.data['insetMm'],.134)
        self.assertEqual(self.data['longestHalfMm'],max(left['halfMm']))
        self.assertLess(left['centerMm'][0],0)
        self.assertGreater(right['centerMm'][0],0)
        # The hand still crosses a box with all six faces moved inward by
        # this amount. Every larger concentric box contains that witness.
        inner = [h-.134 for h in left['halfMm']]
        minimum_scale = max(d/h for d,h in zip(inner,left['halfMm'],strict=True))
        ceiling = 16*prod(h*minimum_scale for h in left['halfMm'])/1e6
        self.assertEqual(self.data['ceilingL'],ceil(ceiling*1e5)/1e5)
        self.assertEqual(self.data['targetL'],1.29655)
        labels = [r for r in study.read('project/nine-band-pair.json')['comparisons'] if r['basis']!='ideal']
        thresholds = [min(r[key] for r in labels) for key in ('coveredL','sampledL','lighterL')]
        self.assertAlmostEqual(self.data['minimumL'],thresholds[0],places=12)
        self.assertEqual(round(thresholds[0],5),self.data['targetL'])
        for target in thresholds+[self.data['targetL']]:
            self.assertLess(self.data['ceilingL'],target)
            scale = (target/case['litres'])**(1/3)
            for d,h in zip(inner,left['halfMm'],strict=True):
                self.assertLess(d,h*scale)

    def test_hand_triangle_witnesses(self):
        half = self.cases[1.3]['chosen']['middle'][0]['halfMm']
        triangles = self.data['handTriangles']
        self.assertCountEqual([v['mesh'] for v in triangles],[28,56])
        for v in triangles:
            vertices,weights = v['vertices'],v['weights']
            self.assertEqual((len(vertices),len(weights)),(3,3))
            self.assertTrue(all(len(point)==3 for point in vertices))
            self.assertTrue(all(0<=w<=1 for w in weights))
            self.assertAlmostEqual(fsum(weights),1,places=12)
            xyz = [fsum(w*x for w,x in zip(weights,axis,strict=True)) for axis in zip(*vertices)]
            depth = min(h-abs(x) for h,x in zip(half,xyz,strict=True))
            self.assertAlmostEqual(depth,v['depthMm'],places=10)
            self.assertGreater(depth,.134)
            # Reconstruct the point in the actual triangle and check that
            # even the conservative rounded ceiling still contains it.
            scale = (self.data['ceilingL']/1.3)**(1/3)
            for h,x in zip(half,xyz,strict=True):
                self.assertLess(abs(x),h*scale)


if __name__=='__main__':
    unittest.main()
