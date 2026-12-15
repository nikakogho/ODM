"""Offline comparisons for the single omitted hand-contact frame."""
from collections import Counter
from hashlib import sha256
import unittest

from scripts import nine_band_transfer as study


PRESETS = ('short','middle','tall')


def strata(rows):
    groups = Counter()
    for r in rows:
        groups[r['priorClear'],r['nearest']] += r['count']
    return groups


def counts(rows):
    out = Counter()
    for r in rows:
        n = r['count']
        out['drawings'] += n
        out['nearest'] += n*(r['nearest'] in r['clear'])
        out['oracle'] += n*bool(r['clear'])
        for k in PRESETS:
            out[k] += n*(k in r['clear'])
    return dict(out)


class Transfer(unittest.TestCase):
    def test_switching_across_meshes_is_not_allowed(self):
        # The first drawing has one choice on each mesh, but no common choice.
        # The second could pass only by switching away from its nearest preset.
        samples = [('short',True,{'short'},{'middle'}),
                   ('tall',True,{'short','middle'},{'short'}),
                   ('middle',False,{'middle'},{'middle'})]
        rows = [dict(nearest=k,priorClear=prior,clear=sorted(a & b)) for k,prior,a,b in samples]
        self.assertEqual(study.survey.summary(rows),dict(
            all=dict(drawings=3,short=1,middle=1,tall=0,nearest=1,oracle=2),
            prior=dict(drawings=2,short=1,middle=0,tall=0,nearest=0,oracle=1)))
        packed = study.histogram([*rows,dict(rows[0],stature=1689)])
        self.assertEqual(len(packed),3)
        repeated, = [r for r in packed if r['count']==2]
        self.assertEqual(repeated,dict(rows[0],count=2))

    def test_control_replay(self):
        report = study.read(study.OUTPUT)
        old = study.read('project/nine-band-replay.json')
        baseline = study.read('project/nine-band-survey.json')
        self.assertEqual((report['clip'],report['frame'],report['poses']),('01_04',3817,1))
        self.assertEqual(report['referenceStatures'],baseline['referenceStatures'])
        self.assertEqual(old['chosen'],study.read('project/nine-band-adjust.json')['chosen'])
        for key,control,prev in zip(PRESETS,report['controls'],baseline['controls'],strict=True):
            self.assertEqual(control['stature'],report['referenceStatures'][key])
            self.assertEqual(control['plane'],prev['plane'])
            self.assertEqual(control['poses'],1)
            self.assertCountEqual(control['events'],PRESETS)
            for events in control['events'].values():
                for index,mesh,side,kind,label,depth in events:
                    self.assertEqual(index,0)
                    self.assertIn(mesh,(0,28,56))
                    self.assertIn(side,('L','R'))
                    self.assertIn(kind,('body','harness','cap','gear','unresolved'))
                    if kind in ('body','harness'):
                        self.assertGreater(depth,0)
                    else:
                        self.assertIsNone(depth)
            ref, = [r for r in old['rows'] if r['shape']==key]
            if key=='short':
                self.assertEqual(ref['events'],[])
                self.assertEqual(control['events'][key],[])
                continue
            event, = ref['events']
            self.assertEqual((event['clip'],event['frame']),('01_04',3817))
            self.assertEqual(event['index'],old['testedFrames']-1)
            self.assertEqual(event['common'],['L / L hand'])
            expected = [[0,n,'L','body','L hand',event[tag]['hits']['L / L hand']]
                        for n,tag in ((28,'coarse'),(56,'fine'))]
            self.assertCountEqual(control['events'][key],expected)

    def test_frequency_transfer(self):
        report = study.read(study.OUTPUT)
        baseline = study.read('project/nine-band-survey.json')
        rows = report['rows']
        self.assertEqual(strata(rows),strata(baseline['rows']))
        self.assertTrue(all(r['clear']==list(PRESETS) for r in baseline['rows']))
        keys = set()
        for row in rows:
            self.assertEqual(set(row),{'count','priorClear','nearest','clear'})
            self.assertIs(type(row['priorClear']),bool)
            self.assertIs(type(row['count']),int)
            self.assertGreater(row['count'],0)
            self.assertEqual(row['clear'],[k for k in PRESETS if k in row['clear']])
            key = (row['priorClear'],row['nearest'],tuple(row['clear']))
            self.assertNotIn(key,keys)
            keys.add(key)
        expected = dict(all=counts(rows),prior=counts([r for r in rows if r['priorClear']]))
        self.assertEqual(report['summary'],expected)
        self.assertEqual((expected['all']['drawings'],expected['prior']['drawings']),(128,108))
        for group,totals in expected.items():
            a,b = (report['byMesh'][k][group] for k in ('28','56'))
            self.assertEqual(a['drawings'],b['drawings'])
            self.assertEqual(a['drawings'],totals['drawings'])
            for k in (*PRESETS,'nearest','oracle'):
                self.assertLessEqual(totals[k],min(a[k],b[k]))
                if k!='oracle':
                    self.assertGreaterEqual(totals[k],a[k]+b[k]-totals['drawings'])
        for path in ('scripts/nine_band_transfer.py','project/nine-band-survey.json','project/nine-band-replay.json'):
            self.assertEqual(report['sources'][path],sha256((study.ROOT/path).read_bytes()).hexdigest())
        for field in ('physicalFit','loadedMotion','adjustmentVerified','continuousClearance'):
            self.assertIsNone(report[field])

    def test_mesh_disagreement(self):
        report = study.read(study.OUTPUT)
        union = report['summary']['all']
        a,b = (report['byMesh'][k]['all'] for k in ('28','56'))
        self.assertCountEqual(report['misses'],PRESETS)
        for preset,miss in report['misses'].items():
            self.assertEqual(miss['disagree'],a[preset]+b[preset]-2*union[preset])
            failed = union['drawings']-union[preset]
            self.assertGreaterEqual(sum(miss['reasons'].values()),failed)
            self.assertTrue(all(0<c<=failed for c in miss['reasons'].values()))
            if miss['insetRangeMm'] is not None:
                low,high = miss['insetRangeMm']
                self.assertTrue(0<low<=high)

    def test_unrelated_exclusions_are_separate(self):
        report = study.read(study.OUTPUT)
        extra,prior = report['extraHarness'],report['summary']['prior']
        self.assertTrue(0<=extra['lostFromPrior']<=extra['affected']<=128)
        self.assertLessEqual(extra['affected']-extra['lostFromPrior'],20)
        self.assertGreaterEqual(sum(extra['labels'].values()),extra['affected'])
        kept = extra['afterBaseline']
        self.assertEqual(kept['drawings'],prior['drawings']-extra['lostFromPrior'])
        for k,count in kept.items():
            self.assertTrue(0<=count<=kept['drawings'])
            self.assertTrue(0<=prior[k]-count<=extra['lostFromPrior'])
