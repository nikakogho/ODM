"""Re-run the changed-frame audit against the original complete-mesh worker."""
import json
import unittest

from scripts import wrist_between as study, wrist_replay as reference


class WristBetween(unittest.TestCase):
    def test_schedule(self):
        rows = study.inputs()
        self.assertEqual(len(rows),7248)
        keys = {(r['clip'],r['frame']) for r in rows}
        self.assertEqual(len(keys),7248)
        self.assertTrue(all(frame%12 for _,frame in keys))
        self.assertEqual(sum(r['flagged'] for r in rows),106)
        counts = json.loads((study.ROOT/'project/wrist-between.json').read_bytes())
        self.assertEqual(counts['source'],study.rig.source.PLAN['files'])
        for clip,summary in counts['byClip'].items():
            checks = [r for r in rows if r['clip']==clip]
            for label, sub in [('all',checks),('clean',[r for r in checks if not r['flagged']])]:
                self.assertEqual(summary[label]['n'],13*len(sub))
                for metric in ['trunk','head','shoulder','handHarness','foreTrunk','foreHarness','armGear','armHarness']:
                    pair = summary[label][metric]
                    self.assertEqual(pair['original']+pair['added']-pair['cleared'],pair['midpoint'])
                for field in ['added','cleared']:
                    self.assertLessEqual(summary[label]['wholeChanges'][field],summary[label]['armHarness'][field])

    def compare(self, rows):
        # Full worker also evaluates a third variant. Hand directions for this
        # unused variant are set to the alternate forearm direction here.
        direct = reference.worker([{**r,'hands':r['arms']} for r in rows])
        actual = study.worker(rows)
        for a,b in zip(direct,actual,strict=True):
            for full,part in zip(a,b,strict=True):
                for mode in ('original','midpoint'):
                    for field in ('trunk','head','shoulder','handHarness','foreHarness','foreTrunk'):
                        self.assertEqual(part[mode][field],full[mode][field])
                    self.assertEqual(part[mode]['armGear'],full[mode]['gear'])
                change = int(full['midpoint']['harness'])-int(full['original']['harness'])
                self.assertEqual(part['change'],change)

    def test_endpoint_and_adverse_cases(self):
        saved = json.loads((study.ROOT/'project/wrist-between.json').read_bytes())['byClip']
        rows = study.inputs()
        checks = []
        for clip,result in saved.items():
            group = [r for r in rows if r['clip']==clip]
            checks.extend([group[0],group[-1],next(r for r in group if r['flagged'])])
            new = result['all']['newCases']
            self.assertEqual(len(new),result['all']['wholeChanges']['added'])
            self.assertEqual([r for r in new if not r['flagged']],result['clean']['newCases'])
            for frame in sorted({r['frame'] for r in new}):
                checks.append(next(r for r in group if r['frame']==frame))
        self.compare(checks)
        self.compare([next(r for r in study.hand.inputs() if r['group']=='left-bent')])

    def test_every_scheduled_pair_matches_full_model_totals(self):
        data = json.loads((study.ROOT/'project/wrist-replay.json').read_bytes())
        profiles = json.loads((study.ROOT/'project/rig-profiles.json').read_bytes())['profiles']
        rows = [r for r in study.hand.inputs() if r.get('scheduled')]
        self.assertEqual(len(rows),662)
        result = study.worker(rows)
        for clip,prior in data['byClip'].items():
            cases = [(dict(**row,frame=None),p['id'],run)
                     for row,runs in zip(rows,result,strict=True) if row['clip']==clip
                     for p,run in zip(profiles,runs,strict=True)]
            counts = study.summary(cases)
            self.assertEqual(counts['n'],prior['n'])
            for field in ('trunk','head','shoulder','handHarness','foreTrunk','foreHarness','armGear'):
                old = prior['gear' if field=='armGear' else field]
                self.assertEqual(counts[field],dict(original=old['original'],midpoint=old['midpoint']['total'],
                    added=old['midpoint']['added'],cleared=old['midpoint']['cleared']))
            for name in ('added','cleared'):
                self.assertEqual(counts['wholeChanges'][name],prior['harness']['midpoint'][name])

    def test_full_resolution_sweep(self):
        from scripts import wrist_cases
        result = wrist_cases.report()
        saved = json.loads((study.ROOT/'project/wrist-cases.json').read_bytes())
        self.assertEqual(result, saved)
        self.assertEqual(len(result['cases']),7)
        for case in result['cases']:
            self.assertFalse(case['flagged'])
            self.assertEqual(set(case['detail']),{'28','56','84'})
            self.assertTrue(case['detail']['28']['midpoint']['crossings'])

    def test_local_failures_can_cancel(self):
        pairs = [({},'a',{'original':{'armHarness':True},'midpoint':{'armHarness':False},'change':0}),
                 ({'frame':12,'flagged':False},'b',{'original':{'armHarness':False},
                                                   'midpoint':{'armHarness':True},'change':1})]
        result = study.summary(pairs)
        self.assertEqual(result['armHarness'],dict(original=1,midpoint=1,added=1,cleared=1))
        self.assertEqual(result['wholeChanges'],dict(added=1,cleared=0))
        self.assertEqual(result['newCases'][0]['build'],'b')
