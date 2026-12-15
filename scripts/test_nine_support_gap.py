"""Verify clock intersections and the common-filter bound from public archives."""
import json
import unittest

from scripts import nine_support_gap as study


def read(name):
    return json.loads((study.ROOT/f'project/nine-{name}.json').read_bytes())


class SupportGap(unittest.TestCase):
    def test_reproduction(self):
        d = read('support-gap')
        self.assertEqual(study.report(),d)
        summary, = [v for s in read('radii')['studies'] if s['mesh']==128
                    for v in s['values'] if v['radiusMm']==10]
        for k,c in zip(('original','turn','midpoint','both'),summary['combined']['counts'],strict=True):
            self.assertEqual(d['quarterByMode'][k]['cases'],c['union']-c['wall'])
        self.assertEqual(d['recordedFrames'],58)
        self.assertIsNone(d['combinedPass'])
        self.assertIsNone(d['physicalFit'])

    def test_second_clock(self):
        fit = read('holdout-joint')
        frames = {p['frame'] for p in fit['poses'] if p['clip']=='01_04'}
        persistent = []
        for r in read('levels')['rows']:
            g, = [v for v in r['results'] if v['label']=='second']
            for e in g['events']:
                if e['mode']==3 and len(e['seen'])==5 and all(
                    not s['wall'] and any(h['part']=='R hand' for h in s['hits']) for s in e['seen']):
                    persistent.append((r['shape'],r['kg'],e['index']))
        self.assertEqual({(a,b) for a,b,_ in persistent},{('tall',60),('tall',90)})
        self.assertEqual([v for v in persistent if v[2] in frames],[('tall',60,444)])
        d = read('support-gap')
        self.assertEqual(d['persistentRightLower'],dict(cases=len(persistent),frames=len({v[2] for v in persistent}),
                         scheduledFrames=1,scheduledCases=1,modelCases=0,bothKeys=0))
        self.assertEqual([(r['frame'],r['shape'],r['kg']) for r in d['scheduledQuarter'] if r['flexModel']],
                         [(3708,'short',60)])
        self.assertEqual(d['gainBoundsCommonFilter'],[0,fit['rows'][1]['joint60']-fit['rows'][0]['joint60']])
        self.assertEqual(fit['retained'],fit['rows'][0]['joint60'])
