"""Check individual pose identities, endpoint sensitivity and mesh refinement."""
import unittest
from scripts import nine_radii as r


def blocked(study,radius,links,endpoint=None):
    result = {}
    for row in study['rows']:
        for group in row['results']:
            for e in group['events']:
                key = (row['shape'],row['kg'],group['label'],e['index'],e['mode'])
                code = 0
                for hit in e['hits']:
                    link = links[hit['i']]
                    if endpoint and link['end'] not in ['shared',endpoint]:
                        continue
                    if hit['gap'] <= (5.5 if link['bit']==32 else radius):
                        code |= link['bit']
                if code or e['wall']:
                    assert key not in result
                    result[key] = -1 if e['wall'] else code
    return result


class Radii(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = r.b.read(r.OUTPUT)
        cls.links = cls.data['links']
        cls.medium,cls.coarse,cls.fine = cls.data['studies']

    def test_replay(self):
        self.assertEqual(self.data['sources'],r.sources())
        self.assertEqual(self.data['lineRadiusMm'],5.5)
        self.assertIsNone(self.data['physicalFit'])
        self.assertIsNone(self.data['loadedMotion'])
        prior = r.b.read(r.replay.OUTPUT)['reports']['sameJunction']['results']
        expected = {(x['shape'],x['kg'],g['label'],p['index'],p['mode']):p['code']
                    for x in prior for g in x['results'] for p in g['problems']}
        self.assertEqual(blocked(self.medium,0,self.links),expected)
        self.assertEqual(self.data['interiorMinMm'],
            [min(x['geometry']['interiorMm'][j] for x in prior) for j in range(6)])
        self.assertTrue(13.5<min(self.data['interiorMinMm'])<13.6)

    def test_counts(self):
        for study in self.data['studies']:
            self.assertEqual(len(study['rows']),9)
            self.assertEqual([v['radiusMm'] for v in study['values']],r.RADII)
            for v in study['values']:
                self.assertEqual([v[k]['n'] for k in ('first','second','combined')],[17778,28533,46311])
                for name,labels in r.inputs.study.GROUPS.items():
                    self.assertEqual(v[name],r.totals(study['rows'],labels,self.links,v['radiusMm']))
                for a,b,c in zip(*(v[k]['counts'] for k in ('first','second','combined'))):
                    self.assertEqual(c,{k:a[k]+b[k] for k in a})
                    self.assertLessEqual(max(c['fixed'],c['projected']),c['union'])
                    self.assertLessEqual(c['union'],c['fixed']+c['projected']-c['wall'])
        self.assertEqual([[c['union'] for c in v['combined']['counts']] for v in self.medium['values']],
                         [[1,2,6,2],[1,2,6,2],[1,3,10,2],[9,6,19,24],[21,9,44,62],[32,15,74,119]])

    def test_round_endpoint_obstruction(self):
        for study in (self.medium,self.fine):
            by_end = {'fixed':set(),'projected':set()}
            right = set()
            for x in study['rows']:
                for group in x['results']:
                    if group['label']=='firstB':
                        continue
                    for event in group['events']:
                        if event['wall']:
                            continue
                        key = (x['shape'],x['kg'],group['label'],event['mode'],event['index'])
                        for h in event['hits']:
                            link = self.links[h['i']]
                            if h['gap']>10:
                                continue
                            self.assertFalse(event['flag'])
                            if link['name']=='lowerTip':
                                self.assertEqual((h['part'],group['label'],event['mode']),('R hand','second',3))
                                right.add(key)
                            else:
                                self.assertEqual((link['name'],h['part']),('upperTip','L hand'))
                            for i,gap in enumerate(h['landmarkMm']):
                                if gap is not None and gap<=10:
                                    self.assertEqual((link['name'],link['side'],i),('upperTip','L',1))
                                    self.assertEqual((x['shape'],group['label']),('short','second'))
                                    by_end[link['end']].add(key)
            self.assertEqual(len(right),22)
            self.assertEqual(len(by_end['fixed']),6)
            self.assertEqual(by_end['projected']-by_end['fixed'],{('short',90,'second',2,3708)})
            self.assertLessEqual(by_end['fixed'],by_end['projected'])

    def test_mesh_and_endpoint(self):
        self.assertEqual([s['mesh'] for s in self.data['studies']],r.MESHES)
        self.assertEqual(len(self.links),24)
        self.assertNotEqual(blocked(self.coarse,0,self.links),blocked(self.medium,0,self.links))
        for end in (None,'fixed','projected'):
            earlier = set()
            for rad in r.RADII:
                medium = blocked(self.medium,rad,self.links,end)
                fine = blocked(self.fine,rad,self.links,end)
                self.assertLessEqual(earlier,set(medium))
                earlier = set(medium)
                self.assertEqual(medium,fine)
