"""Matched reconstruction counts, wall transitions and fixed-wrist controls."""
import unittest
from scripts import nine_grip as study,nine_midpoint as mid


class Grip(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rep = study.b.read(study.OUTPUT)
        cls.check = study.b.read(mid.OUTPUT)

    def test_inputs(self):
        self.assertEqual(self.rep['sources'],study.sources())
        self.assertEqual(self.check['sources'],mid.sources())
        self.assertEqual(self.rep['branches'],list(study.prior.BRANCHES))
        self.assertEqual(len(self.rep['breakdown']),9)
        self.assertIsNone(self.rep['loadedMotion'])
        self.assertIsNone(self.rep['gripVerified'])
        self.assertEqual(self.rep['coverage'],{
            '01_02':dict(total=4346,complete=3728,missingExtra=0,flagged=114),
            '01_04':dict(total=4298,complete=4182,missingExtra=0,flagged=2)})

    def test_common_samples(self):
        for label,t in self.rep['totals'].items():
            original = t['modes']['original']
            if label!='alternate':
                n,a,b = (21456,237,57) if label=='first' else (30164,24,152)
                self.assertEqual(original['wallClear'],n)
                self.assertEqual(original['ownBlocked'][::8],[a,b])
            cases = [r['clips'][label] for r in self.rep['breakdown']]
            for key in ('clean','shared'):
                self.assertEqual(t[key],sum(r[key] for r in cases))
            self.assertTrue(0<t['clean']<=t['shared']<=t['total'])
            for mode,row in t['modes'].items():
                self.assertEqual(row['wallClear'],original['wallClear']-row['lostToWall']+row['gainedFromWall'])
                self.assertGreaterEqual(row['wallClear'],t['shared'])
                for key,table in [('shared','blocked'),('clean','filtered')]:
                    q = row[key]
                    for j,n in enumerate(q['blocked']):
                        self.assertEqual(n,sum(r[table][mode][j] for r in cases))
                        self.assertEqual(n,original[key]['blocked'][j]+q['new'][j]-q['cleared'][j])
                        self.assertLessEqual(n,row['shared']['blocked'][j])
                        self.assertLessEqual(n,row['ownBlocked'][j])
                        self.assertLessEqual(n,q['hands'][j]+q['arms'][j])
                        self.assertLessEqual(n,sum(q[k][j] for k in ('upper','lower','back','line')))
                        self.assertLessEqual(row['lostBlocked'][j],row['lostToWall'])
                        self.assertLessEqual(row['gainedBlocked'][j],row['gainedFromWall'])
            for a,z in [('original','turn'),('midpoint','both')]:
                self.assertEqual(t['modes'][a]['shared']['arms'],t['modes'][z]['shared']['arms'])

    def test_synthetic_wall_changes(self):
        # A blocked case disappearing into the wall must never count as cleared.
        data = [dict(flag=False,hits=[[1]*9,[-1]*9,[0]*9,[0]*9]),
                dict(flag=True,hits=[[0]*9,[0]*9,[1]*9,[1]*9]),
                dict(flag=False,hits=[[0]*9,[0]*9,[0]*9,[0]*9])]
        result = study.compare(data)
        self.assertEqual(result['shared'],2)
        turn = result['modes']['turn']
        self.assertEqual(turn['lostBlocked'],[1]*9)
        self.assertEqual(turn['shared']['cleared'],[0]*9)
        both = result['modes']['both']
        self.assertEqual(both['shared']['new'],[1]*9)
        self.assertEqual(both['clean']['new'],[0]*9)

    def test_paired_conflicts(self):
        from scripts import nine_grip_overlap as overlap,nine_grip_recheck as recheck
        count = study.b.read(overlap.OUTPUT)
        self.assertEqual(count['sources'],overlap.sources())
        second = count['clips']['second']
        self.assertEqual([second['shared'][m]['allLower'] for m in study.cases.MODES],[0,50,231,391])
        self.assertEqual(second['clean']['both']['allLower'],391)
        self.assertEqual(second['shared']['everyModeAndLayout'],0)
        data = study.b.read(recheck.OUTPUT)
        self.assertEqual(data['sources'],recheck.sources())
        rows = [x for x in data['rows'] if x['before']]
        self.assertEqual(len(rows),28)
        self.assertEqual(sum(x['both']['deg'] is not None for x in rows),26)
        self.assertEqual(sum(x['both']['code']<0 for x in rows),1)
        self.assertEqual(sum(x['both']['deg']==0 for x in rows),9)
        self.assertEqual(self.check['retained'],0)

    def test_changed_wrist(self):
        rows = self.check['rows']
        self.assertEqual(len(rows),30)
        self.assertEqual(sum(r['before'] for r in rows),28)
        self.assertFalse(any(r['flagged'] for r in rows))
        self.assertEqual(self.check['retained'],sum(r['before'] and r['both'] for r in rows))
        for r in rows:
            self.assertGreater(r['shiftMm'],0)
            self.assertEqual([x['mesh'] for x in r['runs']],[32,64,128])
