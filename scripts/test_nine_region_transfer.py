"""Offline checks for reflected grid indices and per-drawing unions."""
from hashlib import sha256
from itertools import product
import unittest
from unittest.mock import patch

from scripts import nine_region_transfer as study


SURFACES = ('body','ends','harness','gear')
FLAGS = {'surface','confirmed','guardOnly','clear','left','right','28','56',*SURFACES}


def masks(**fields):
    return {name:fields.get(name,0) for name in (*SURFACES,'guard')}


class Projection(unittest.TestCase):
    def test_mirror_only_x(self):
        cells = [[0,0,0],[1,1,0],[2,0,1],[0,1,1]]
        left,right = study.mirrored(cells,(6,2,2))
        self.assertEqual(left,2**0+2**7+2**14+2**18)
        self.assertEqual(right,2**5+2**10+2**15+2**23)

    def test_guard_and_unselected_cells(self):
        pair = (0b0010,0b0100)
        outside = masks(body=1,ends=8,guard=9)
        self.assertEqual(study.classify(pair,outside,outside),{'clear'})
        self.assertEqual(study.classify(pair,masks(guard=2),outside),{'guardOnly'})
        self.assertEqual(study.classify(pair,masks(guard=4),masks(gear=2)),
                         {'surface','gear','left','56'})

    def test_confirmation_needs_matching_cell_and_category(self):
        pair = (0b000011,0b110000)
        for a,b in product(SURFACES,repeat=2):
            for bit,side in [(1,'left'),(2,'left'),(32,'right')]:
                with self.subTest(coarse=a,fine=b,bit=bit):
                    # Both masks include the same outside cell. It cannot confirm a hit.
                    coarse = masks(**{a:1|8})
                    fine = masks(**{b:bit|8})
                    expected = {a,b,'28','56','surface','left',side}
                    if a==b and bit==1:
                        expected.add('confirmed')
                    self.assertEqual(study.classify(pair,coarse,fine),expected)

    def test_no_confirmation_across_frames(self):
        pair = (1,2)
        quiet = study.classify(pair,masks(),masks())
        uncertain = study.classify(pair,masks(guard=1),masks())
        coarse = study.classify(pair,masks(body=1),masks())
        fine = study.classify(pair,masks(),masks(body=1))
        both = study.classify(pair,masks(ends=2),masks(ends=2))
        self.assertEqual(study.combined([quiet,quiet]),{'clear'})
        self.assertEqual(study.combined([quiet,uncertain]),{'guardOnly'})
        self.assertEqual(study.combined([coarse,quiet,uncertain,fine]),
                         {'surface','left','body','28','56'})
        self.assertEqual(study.combined([coarse,both,uncertain]),
                         {'surface','confirmed','body','ends','left','right','28','56'})
        results = [study.combined(sequence) for sequence in (
            [coarse,coarse,fine],[uncertain,both],[quiet,quiet],[uncertain,quiet])]
        self.assertEqual(study.count(results),
                         {'drawings':4,'surface':2,'confirmed':1,'guardOnly':1,'clear':1,
                          'left':1,'right':1,'28':2,'56':2,'body':1,'ends':1,'gear':0,'harness':0})

    def test_cohort_excludes_controls_and_counts_drawings_once(self):
        region = dict(dims=[4,1,1],cells=[[0,0,0]],stepMm=1,originMm=[0,0,0],offsets=[])
        data = [[(masks(),masks()) for _ in study.POSES] for _ in range(6)]
        # Controls precede the sample. Only the middle sample drawing qualifies.
        data[3][0] = masks(gear=8),masks(gear=8)
        data[4][0] = masks(body=1),masks()
        data[4][1] = masks(),masks(body=1)
        data[5][1] = masks(guard=8),masks()
        with patch.object(study,'read',return_value=region):
            rows = study.summarize(data,{1},region)
        aggregate = rows[-1]
        self.assertEqual(aggregate['controls']['clear'],3)
        self.assertEqual(aggregate['all']['surface'],2)
        self.assertEqual(aggregate['all']['confirmed'],1)
        self.assertEqual(aggregate['all']['guardOnly'],1)
        self.assertEqual(aggregate['prior']['drawings'],1)
        self.assertEqual(aggregate['prior']['body'],1)
        self.assertEqual(aggregate['prior']['confirmed'],0)


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = study.read(study.OUTPUT)
        cls.rows = {row['pose']:row for row in cls.report['rows']}

    def test_source_hashes_and_selected_indices(self):
        pins = self.report['sources']
        self.assertEqual(pins,study.sources())
        self.assertEqual(self.report['workerHash'],sha256(study.WORKER.encode()).hexdigest())
        self.assertIn('project/nine-region.json',pins)
        for path,digest in pins.items():
            self.assertEqual(sha256((study.ROOT/path).read_bytes()).hexdigest(),digest,path)
        shape = study.read('project/nine-region.json')
        self.assertEqual(len(shape['cells']),self.report['cellsPerSide'])
        self.assertAlmostEqual(self.report['perSideL'],len(shape['cells'])*shape['stepMm']**3/1e6)
        for key in ('actualPacking','adjustmentVerified','loadedMotion','physicalFit'):
            self.assertIsNone(self.report[key])
        nx,ny,nz = shape['dims']
        left,right = study.mirrored(shape['cells'],shape['dims'])
        self.assertFalse(left&right)
        # Enumerate the field in storage order, without using the projection formula.
        coords = [(x,y,z) for z in range(nz) for y in range(ny) for x in range(nx)]
        for mask,flip in ((left,False),(right,True)):
            self.assertEqual(mask.bit_count(),len(shape['cells']))
            picked = {(nx-x-1 if flip else x,y,z) for i,(x,y,z) in enumerate(coords) if (mask>>i)&1}
            self.assertEqual(picked,set(map(tuple,shape['cells'])))

    def test_pose_set(self):
        selected = [('synthetic',0),('01_04',3817),('01_04',3818)]
        selected.extend(('01_02',f) for f in (1292,1312,1313,1314,1315,1318,1319))
        self.assertCountEqual([(p['clip'],p['frame']) for p in self.report['poses']],selected)
        self.assertCountEqual([r['pose'] for r in self.report['rows']],[*range(len(selected)),'all'])

    def test_partitions_and_subsets(self):
        for row in self.report['rows']:
            self.assertEqual(row['controls']['surface'],0)
            for name,n in [('all',128),('prior',108),('controls',3)]:
                counts = row[name]
                self.assertEqual(set(counts),FLAGS|{'drawings'})
                self.assertTrue(all(type(v) is int and 0<=v<=n for v in counts.values()))
                self.assertEqual(counts['drawings'],n)
                self.assertEqual(sum(counts.get(k,0) for k in ('surface','guardOnly','clear')),n)
                hits = counts.get('surface',0)
                for labels in (SURFACES,('28','56'),('left','right')):
                    values = [counts.get(k,0) for k in labels]
                    self.assertLessEqual(max(values),hits)
                    self.assertGreaterEqual(sum(values),hits)
                self.assertLessEqual(counts.get('confirmed',0),counts.get('28',0)+counts.get('56',0)-hits)
            for key in FLAGS:
                self.assertTrue(0<=row['all'].get(key,0)-row['prior'].get(key,0)<=20)

    def test_union_across_poses(self):
        for cohort,n in [('all',128),('prior',108),('controls',3)]:
            overall = self.rows['all'][cohort]
            poses = [r[cohort] for i,r in self.rows.items() if i!='all']
            for label in FLAGS-{'guardOnly','clear'}:
                values = [p.get(label,0) for p in poses]
                self.assertTrue(max(values)<=overall.get(label,0)<=min(n,sum(values)))
            self.assertLessEqual(overall.get('guardOnly',0),sum(p.get('guardOnly',0) for p in poses))
            self.assertLessEqual(overall.get('clear',0),min(p.get('clear',0) for p in poses))

    def test_paired_marginals_at_3817(self):
        baseline = study.read('project/nine-band-transfer.json')
        self.assertEqual((baseline['clip'],baseline['frame']),('01_04',3817))
        index, = [i for i,p in enumerate(self.report['poses']) if (p['clip'],p['frame'])==('01_04',3817)]
        for cohort in ('all','prior'):
            old = baseline['summary'][cohort]
            new = self.rows[index][cohort]
            joint = self.report['paired'][cohort]
            self.assertTrue(all(type(v) is int and v>=0 for v in joint.values()))
            self.assertEqual(joint['bothClear']+joint['newlyLost'],old['oracle'])
            self.assertEqual(joint['bothBlocked']+joint['recovered'],old['drawings']-old['oracle'])
            self.assertEqual(joint['bothBlocked']+joint['newlyLost'],new['surface'])
            self.assertEqual(joint['bothClearGuardOnly']+joint['recoveredGuardOnly'],new['guardOnly'])
            clear = 0
            for key in ('bothClear','recovered'):
                self.assertLessEqual(joint[key+'GuardOnly'],joint[key])
                clear += joint[key]-joint[key+'GuardOnly']
            self.assertEqual(clear,new['clear'])


if __name__=='__main__':
    unittest.main()
