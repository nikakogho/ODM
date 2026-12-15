"""Cross-check mirrored storage volumes when only the lateral centre is fixed."""
from itertools import product
from importlib.util import find_spec
from math import prod
import unittest

from scripts import nine_lower_offset as study


def largest_pair(dims,blocked):
    """For every x end plane and y/z rectangle, find the widest clear pair."""
    nx,ny,nz = dims
    widths = [[0]*ny for _ in range(nz)]
    best = 0
    for x in range(nx//2):
        for z,y in product(range(nz),range(ny)):
            start = nx*(y+ny*z)
            if blocked >> (start+x) & 1 or blocked >> (start+nx-1-x) & 1:
                widths[z][y] = 0
            else:
                widths[z][y] += 1
        for z0 in range(nz):
            column = [x+1]*ny
            for z in range(z0,nz):
                column = list(map(min,column,widths[z]))
                if not any(column):
                    break
                for y0 in range(ny):
                    width = x+1
                    for y in range(y0,ny):
                        width = min(width,column[y])
                        if not width:
                            break
                        best = max(best,2*width*(y-y0+1)*(z-z0+1))
    return best


class Pair(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = study.read(study.base.OUTPUT)
        cls.actual = {mask:study.pair(cls.base,mask) for mask in ('guarded','surface')}

    def test_exact_maxima(self):
        data = self.base
        dims,step = data['dims'],data['stepMm']
        nx,ny,_ = dims
        for name,pair in self.actual.items():
            row, = [r for r in data['rows'] if (r['shape'],r['mask'])==('common',name)]
            bits = int(row['blockedHex'],16)
            self.assertEqual(pair['cells'],largest_pair(dims,bits))
            # Both pairs attain the upper bound set by the less spacious half.
            self.assertEqual(pair['cells'],2*min(b['cells'] for b in row['independent']['boxes']))
            self.assertAlmostEqual(pair['litres'],pair['cells']*step**3/1e6)
            a,b = pair['boxes']
            self.assertEqual(a['lo'][0]+b['hi'][0],nx)
            self.assertEqual(a['hi'][0]+b['lo'][0],nx)
            self.assertLessEqual(a['hi'][0],b['lo'][0])
            for key in ('lo','hi'):
                self.assertEqual(a[key][1:],b[key][1:])
            for box in (a,b):
                spans = []
                for k,(lo,hi,n) in enumerate(zip(box['lo'],box['hi'],dims,strict=True)):
                    self.assertTrue(0 <= lo < hi <= n)
                    spans.append(range(lo,hi))
                    center = data['originMm'][k]+(lo+hi-n)*step/2
                    self.assertAlmostEqual(box['centerMm'][k],center)
                    self.assertAlmostEqual(box['halfMm'][k],(hi-lo)*step/2)
                self.assertEqual(prod(map(len,spans)),box['cells'])
                self.assertEqual(2*box['cells'],pair['cells'])
                self.assertFalse(any((bits>>(x+nx*(y+ny*z))) & 1 for x,y,z in product(*spans)))

    def test_needs_only_lateral_symmetry(self):
        # Free a corner and its x reflection with no matching opposite y/z corner.
        dims = [6,4,3]
        free = {x+6*y for x,y in product((0,1,4,5),range(2))}
        bits = sum(1<<i for i in range(prod(dims)) if i not in free)
        row = dict(shape='common',mask='guarded',blockedHex=format(bits,'x'))
        data = dict(dims=dims,offsets=[-3,-2,-1.5],originMm=[0,1,2],stepMm=10,rows=[row])
        pair = study.pair(data,'guarded')
        self.assertEqual(pair['cells'],8)
        self.assertEqual([b['centerMm'] for b in pair['boxes']],[[-20,-9,-8],[20,-9,-8]])

    def test_central_scaling(self):
        representative = study.representative()
        left,right = representative
        self.assertEqual(left['halfMm'],right['halfMm'])
        self.assertAlmostEqual(left['centerMm'][0]+right['centerMm'][0],0)
        ratios = []
        for original,b in zip(self.actual['guarded']['boxes'],representative,strict=True):
            self.assertEqual(original['centerMm'],b['centerMm'])
            self.assertAlmostEqual(8*prod(b['halfMm'])/1e6,.95,places=11)
            for a,h in zip(original['halfMm'],b['halfMm'],strict=True):
                self.assertTrue(0<h<a)
                ratios.append(h/a)
        self.assertAlmostEqual(min(ratios),max(ratios),places=12)

    def test_archived_pairs(self):
        report = study.read(study.OUTPUT)
        self.assertEqual(report['sources'],study.sources())
        self.assertEqual(report['representative'],study.representative())
        self.assertEqual(report['representativeL'],1.9)
        self.assertEqual((report['gridPoses'],report['omittedFrames']),(734,7178))
        for key in ('extraHarness','extraEquipment','continuousClearance','loadedMotion','actualPacking','physicalFit'):
            self.assertIsNone(report[key])
        for k,origin in enumerate(self.base['originMm']):
            center = sum(b['centerMm'][k] for b in report['representative'])/2
            self.assertAlmostEqual(report['shiftMm'][k],center-origin)
        self.assertCountEqual([r['mask'] for r in report['rows']],self.actual)
        for row in report['rows']:
            for k,v in self.actual[row['mask']].items():
                self.assertEqual(row[k],v)
        trade = study.read(study.scope.OUTPUT)['rows']
        for row in [*report['rows'],report]:
            volume = row.get('litres',report['representativeL'])
            self.assertCountEqual([c['carriedM'] for c in row['comparison']],[10,32])
            for c in row['comparison']:
                stock, = [s for s in trade if s['carriedM']==c['carriedM']]
                ideal,*samples = stock['sampledL']
                self.assertEqual(c['idealWithin'],ideal<=volume)
                self.assertEqual(c['sampledCount'],sum(v<=volume for v in samples))
                self.assertEqual(c['coveredCount'],sum(v<=volume for v in stock['boundedL'][1:]))

    def test_prior_step_appears_clear(self):
        step, = [p for p in study.read('project/rig-poses.json')['poses'] if p['id']=='right-step']
        result = study.scan([dict(clip='step',frame=0,pose=step)])
        self.assertEqual(result,dict(events=[],complete=True))

    def test_contacts(self):
        report = study.read(study.OUTPUT)
        result = report['search']
        hand = study.read('project/nine-hand-review.json')['rows']
        excluded = {(e['clip'],e['frame']+d) for r in hand for e in r['events'] for d in range(-12,13)}
        excluded.update((r['clip'],r['frame']) for r in self.base['additional'])
        for i,event in enumerate(result['events']):
            self.assertNotEqual(event['frame']%12,0)
            self.assertNotIn((event['clip'],event['frame']),excluded)
            self.assertNotIn('pose',event)
            self.assertRegex(event['poseDigest'],r'^[0-9a-f]{64}$')
            coarse,fine = [{k for k,v in event[mesh]['contacts'].items() if v.get('shrinkMm',0)>0}
                           for mesh in ('coarse','fine')]
            self.assertCountEqual(event['common'],coarse & fine)
            if event['common']:
                self.assertEqual(i,len(result['events'])-1)
        self.assertEqual(result['complete'],not any(e['common'] for e in result['events']))
        attempted = 3*report['omittedFrames']
        if not result['complete']:
            last = result['events'][-1]
            attempted = 3*last['index']+('short','middle','tall').index(last['shape'])+1
        self.assertEqual(report['testedDrawingFrames'],attempted)

    def test_cached_contact(self):
        events = study.read(study.OUTPUT)['search']['events']
        if not events:
            self.skipTest('No contact frame in the archive')
        event = events[-1]
        clip,frame = event['clip'],event['frame']
        self.assertIn(clip,study.read('project/rig-poses.json')['hashes'])
        if not ((study.ROOT/'tmp/pose-study'/(clip+'.c3d')).is_file() and find_spec('ezc3d')):
            self.skipTest('Requires the cached motion clip and ezc3d')
        from scripts import rig_replay as replay
        raw = replay.rig.source.load(clip,replay.rig.LABELS)
        single = {k:v[frame:frame+1] for k,v in raw.items()}
        vectors,_ = replay.rig.features(replay.rig.project(single)[0])
        row = dict(clip=clip,frame=frame,pose=replay.pose(vectors[0]))
        self.assertIn(dict(event,index=0),study.scan([row])['events'])
