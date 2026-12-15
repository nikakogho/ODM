"""Reconcile contact overlap and potential recoveries without survey records."""
from hashlib import sha256
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT/'project'/f'nine-{name}.json').read_bytes())


def counts(rows):
    return {r['label']:(r['affected'],r['isolated'],r['recoverable']) for r in rows}


class Overlap(unittest.TestCase):
    def test_repeat_meshes_and_bilateral_family(self):
        from scripts.nine_contact_groups import flags_by_mesh, summarize
        hit = 'L hip / L hand'
        a = dict(labels=[hit],hits=[],L=[False,False],R=[False,False])
        b = dict(a,R=[False,True])
        meshes = {'28':[a,a],'56':[a,b]}
        flags = flags_by_mesh(meshes)
        self.assertEqual(flags,{hit,'R hip / R thigh'})
        r = summarize([flags],{0})
        self.assertEqual(counts(r['groups']),{'Hip':(1,1,1)})
        self.assertEqual(sum(x['recoverable'] for x in r['labels']),0)
        with self.assertRaises(ValueError):
            flags_by_mesh(dict(meshes,**{'56':[dict(b,hits=['equipment'])]}))
        with self.assertRaises(ValueError):
            summarize([flags],{1})

    def test_single_pair_source_and_eligibility(self):
        from scripts.nine_contact_groups import family, summarize
        a,b,c = 'Chest / R arm','Chest / L arm','Waist / L thigh'
        # Drawing 2 needs both chest contacts removed. Drawing 3 needs two
        # sources changed. Drawing 5 fails a separate check either way.
        flags = [set(),{a},{a,b},{a,c},{c},{c},set()]
        r = summarize(flags,{0,1,2,3,4})
        self.assertEqual((r['drawings'],r['geometryMiss'],r['eligibleMiss']),(7,5,4))
        self.assertEqual((r['joint'],r['withoutGeometry']),(1,5))
        self.assertEqual(counts(r['labels']),{a:(3,1,1),b:(1,0,0),c:(3,2,1)})
        self.assertEqual(family(a),family(b))
        self.assertNotEqual(family(a),family(c))
        self.assertEqual(counts(r['groups']),{family(a):(3,2,2),family(c):(3,2,1)})
        hist = {x['labels']:(x['drawings'],x['eligible']) for x in r['multiplicity'] if x['labels']}
        self.assertEqual(hist,{1:(3,2),2:(2,2)})


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = read('contact-groups')
        cls.holdout = read('holdout-joint')

    def test_prior_controls(self):
        self.assertEqual(self.report['poses'],60)
        for key in ('physicalFit','actualPacking','adjustmentVerified','loadedMotion'):
            self.assertIsNone(self.report[key])
        for path,digest in self.report['sources'].items():
            self.assertEqual(digest,sha256((ROOT/path).read_bytes()).hexdigest(),path)
        dev = self.report['rows']['development']
        val = self.report['rows']['independent']
        old = next(row for row in read('trim-stance')['rows'] if row['case']=='trimmed')
        new = next(row for row in self.holdout['rows'] if row['case']=='trimmed')
        self.assertEqual(read('region-trim')['rows']['all']['storage60'],128)
        self.assertEqual(dev['joint'],old['matched']['pass60'])
        self.assertEqual(dev['withoutGeometry'],old['all128']['pass60'])
        self.assertEqual(val['joint'],new['joint60'])
        self.assertEqual(val['withoutGeometry'],new['withoutGeometry'])
        self.assertEqual([dev['eligibleMiss'],val['eligibleMiss']],[11,16])
        for row,prior in ((dev,self.holdout['reference51']),(val,self.holdout['baseline'])):
            self.assertEqual(row['drawings'],128)
            self.assertEqual(row['geometryMiss'],128-prior['geometryClear'])
            self.assertEqual(row['withoutGeometry']-row['joint'],row['eligibleMiss'])
            affected = {x['label']:x['affected'] for x in row['labels']}
            for label,total in prior['harnessLabels'].items():
                self.assertGreaterEqual(affected[label],total)
            if row is val:
                self.assertEqual(affected,prior['harnessLabels'])

    def test_contact_multiplicity(self):
        for r in self.report['rows'].values():
            clear, = [x for x in r['multiplicity'] if x['labels']==0]
            self.assertEqual(clear['drawings'],r['drawings']-r['geometryMiss'])
            self.assertEqual(clear['eligible'],r['joint'])
            hist = [x for x in r['multiplicity'] if x['labels']]
            self.assertEqual(len(hist),len({h['labels'] for h in hist}))
            self.assertEqual(sum(h['drawings'] for h in hist),r['geometryMiss'])
            self.assertEqual(sum(h['eligible'] for h in hist),r['eligibleMiss'])
            self.assertEqual(sum(h['labels']*h['drawings'] for h in hist),
                             sum(x['affected'] for x in r['labels']))
            self.assertTrue(all(0<=h['eligible']<=h['drawings'] for h in hist))
            for bucket in ('labels','groups'):
                self.assertEqual(len(r[bucket]),len(counts(r[bucket])))
                for x in r[bucket]:
                    self.assertTrue(0<=x['recoverable']<=x['isolated']<=x['affected']<=r['geometryMiss'])
            for key,field,limit in (('isolated','drawings','geometryMiss'),
                                    ('recoverable','eligible','eligibleMiss')):
                single = sum(h[field] for h in hist if h['labels']==1)
                self.assertEqual(single,sum(x[key] for x in r['labels']))
                self.assertTrue(single<=sum(x[key] for x in r['groups'])<=r[limit])
