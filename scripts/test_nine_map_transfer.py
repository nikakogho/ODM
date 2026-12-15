"""Check occupancy unions and capacities from archived cell indices only."""
from hashlib import sha256
import json
from math import prod
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
SHAPES = ('short','middle','tall')
SETS = ('original','additional','pooled')


def read(name):
    return json.loads((ROOT/'project'/(name+'.json')).read_bytes())


def largest_box(dims, blocked):
    """Solve each depth interval as a 2D largest rectangle in a binary image."""
    nx,ny,nz = dims
    best = 0
    # For a fixed front layer, retain only columns open through the back.
    for front in range(nz):
        free = [True]*(nx*ny)
        for back in range(front,nz):
            heights = [0]*nx
            for y in range(ny):
                for x in range(nx):
                    i = y*nx+x
                    free[i] &= i+back*nx*ny not in blocked
                    heights[x] = heights[x]+1 if free[i] else 0
                # Every rectangle ending on this row reaches the height of
                # its shortest column. Keep the earliest start at each height.
                active = []
                for x,h in enumerate([*heights,0]):
                    start = x
                    while active and active[-1][1]>h:
                        start,prior = active.pop()
                        best = max(best,(x-start)*prior*(back-front+1))
                    if h and (not active or active[-1][1]<h):
                        active.append((start,h))
    return best


class MapTransfer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read('nine-map-transfer')
        cls.rows = {r['shape']:r for r in cls.data['rows']}

    def test_source_identity(self):
        pins = self.data['sources']
        self.assertIn('scripts/nine_map_transfer.py',pins)
        self.assertIn('scripts/nine_sweep_map.js',pins)
        for source in ('nine-pose-holdout','nine-sweep-map'):
            self.assertIn('project/'+source+'.json',pins)
            for name,digest in read(source)['sources'].items():
                self.assertEqual(pins[name],digest)
        for path,expected in pins.items():
            self.assertEqual(sha256((ROOT/path).read_bytes()).hexdigest(),expected,path)
        for field in ('continuousClearance','installedVolume','independentPerformer','physicalFit'):
            self.assertIsNone(self.data[field])

    def test_pose_population(self):
        replay = read('rig-replay')
        holdout = read('nine-pose-holdout')
        groups = self.data['groups']
        self.assertEqual(groups,holdout['groups'])
        self.assertTrue(all(type(n) is int and n>0 for n in groups.values()))
        self.assertEqual(sum(groups.values()),self.data['totalAdditional'])
        total = 0
        for clip,counts in holdout['counts'].items():
            scheduled = replay['counts'][clip]['kept']
            self.assertEqual(scheduled,counts['scheduled'])
            self.assertEqual(self.data['clips'][clip],counts['additional'])
            total += scheduled-counts['window']-counts['turn']
        self.assertEqual(total,self.data['totalAdditional'])
        self.assertEqual(total,sum(self.data['clips'].values()))
        available = {k:n for k,n in replay['groupCounts'].items()
                     if k not in ('left-turn','right-turn')}
        self.assertEqual(set(groups),set(available))
        for name,n in groups.items():
            self.assertLessEqual(n,available[name])
        # Only scheduled offsets inside an earlier window can remove a
        # non-turn record. The centre is already in the original turn set.
        windows = {(e['clip'],e['frame']+d) for r in read('nine-hand-review')['rows']
                   for e in r['events'] for d in e['sampledOffsets']
                   if d and (e['frame']+d)%replay['stride']==0}
        self.assertLessEqual(sum(available.values())-sum(groups.values()),len(windows))

    def test_original_includes_neighbouring_frames(self):
        baseline = read('nine-sweep-map')
        for field in ('dims','offsets','stepMm'):
            self.assertEqual(self.data[field],baseline[field])
        self.assertEqual(baseline['poses'],51+len(baseline['extraFrames']))
        for r in [*baseline['rows'],baseline['common']]:
            shape = r.get('shape','common')
            expected = set(r['blocked'])
            if shape!='common':
                meshes = r['byMesh']
                self.assertEqual(expected,set(meshes['28']['blocked'])|set(meshes['56']['blocked']))
            actual = self.rows[shape]['original']
            self.assertEqual(set(actual['blocked']),expected)
            self.assertEqual(actual['openCells'],r['solution']['freeCells'])
            self.assertAlmostEqual(actual['largestL'],r['solution']['box']['litres'],places=8)

    def test_unions(self):
        self.assertCountEqual([r['shape'] for r in self.data['rows']],[*SHAPES,'common'])
        for row in self.rows.values():
            old,added,pooled = [set(row[k]['blocked']) for k in SETS]
            self.assertEqual(pooled,old|added)
            self.assertEqual(row['newBlocked'],len(added-old))
            # Each clip layer retains the entire earlier screen.
            self.assertEqual(set(row['byClip']),set(self.data['clips']))
            layers = [set(layer['blocked']) for layer in row['byClip'].values()]
            self.assertTrue(all(old<=layer for layer in layers))
            self.assertEqual(set.union(*layers),pooled)
            for metric in ('openCells','openL','largestL'):
                self.assertLessEqual(row['pooled'][metric],min(row[k][metric] for k in SETS[:2]))
        for key in SETS:
            union = set().union(*(self.rows[s][key]['blocked'] for s in SHAPES))
            self.assertEqual(set(self.rows['common'][key]['blocked']),union)
        for clip in self.data['clips']:
            union = set().union(*(self.rows[s]['byClip'][clip]['blocked'] for s in SHAPES))
            self.assertEqual(set(self.rows['common']['byClip'][clip]['blocked']),union)
        prior = read('nine-sweep-map')['withoutContainment']
        surface = self.data['surfaceOnly']
        self.assertLessEqual(set(prior['blocked']),set(surface['blocked']))
        self.assertLessEqual(set(surface['blocked']),set(self.rows['common']['pooled']['blocked']))

    def test_capacity_and_cuboids(self):
        dims = self.data['dims']
        self.assertEqual(dims,[16,12,8])
        total = prod(dims)
        litres = self.data['stepMm']**3/1_000_000
        self.assertAlmostEqual(litres*6**3,read('nine-reserve')['reserveL'],places=8)
        for shape,row in self.rows.items():
            layers = {k:row[k] for k in SETS}
            layers.update(row['byClip'])
            if shape=='common':
                layers['surfaceOnly'] = self.data['surfaceOnly']
            for key,d in layers.items():
                with self.subTest(shape=shape,sample=key):
                    indices = d['blocked']
                    blocked = set(indices)
                    self.assertTrue(all(type(i) is int and 0<=i<total for i in indices))
                    self.assertEqual(len(blocked),len(indices))
                    self.assertEqual(d['openCells'],total-len(blocked))
                    self.assertAlmostEqual(d['openL'],d['openCells']*litres,places=8)
                    self.assertLessEqual(d['largestL'],d['connectedL']+1e-10)
                    self.assertLessEqual(d['connectedL'],d['openL']+1e-10)
                    cells = largest_box(dims,blocked)
                    self.assertEqual(d['box']['cells'],cells)
                    self.assertAlmostEqual(d['largestL'],cells*litres,places=8)


class CuboidCheck(unittest.TestCase):
    def test_open_blocked_and_split(self):
        self.assertEqual(largest_box((4,3,2),set()),24)
        self.assertEqual(largest_box((4,3,2),set(range(24))),0)
        self.assertEqual(largest_box((4,3,2),set(range(1,24,4))),12)
        # Index 3 and 4 are on opposite sides of consecutive rows.
        self.assertEqual(largest_box((4,2,1),set(range(8))-{3,4}),1)


if __name__=='__main__':
    unittest.main()
