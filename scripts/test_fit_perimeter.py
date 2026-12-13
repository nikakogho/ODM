"""Offline controls using synthetic rings and the saved aggregate comparison."""
import json
import math
import subprocess
import unittest

from scripts import fit_perimeter as study


def direct(points):
    return math.fsum(math.dist(a,b) for a,b in zip(points,points[1:]+points[:1]))


class Controls(unittest.TestCase):
    def test_chords_and_circle(self):
        for n in (52,80,4096):
            ring = [[174*math.sin(math.tau*i/n),113*math.cos(math.tau*i/n)] for i in range(n)]
            self.assertAlmostEqual(study.perimeter(174,113,n),direct(ring),places=10)
            self.assertAlmostEqual(study.perimeter(100,100,n),200*n*math.sin(math.pi/n),places=10)
            self.assertLess(study.perimeter(100,100,n),math.tau*100)
        for args in [(1,0,80),(math.inf,1,52),(1,1,51)]:
            with self.assertRaises(ValueError):
                study.perimeter(*args)

    def test_actual_drawing_rings_at_waist(self):
        # The inner surface has matching vertices above and below zero.
        # The separate flare variant inserts the same perimeter at zero.
        script = """
const model=require('./desk/fit-model.js'), flare=require('./desk/fit-flare.js');
const form={waistWidth:348,waistDepth:226,chestWidth:320,chestDepth:235,hipWidth:382,
            shoulderWidth:410,chestHeight:218,shoulderHeight:370};
const parts=model.build(form,model.select(form,'independent',1));
const positions=(ps,name)=>ps.find(p=>p.name===name).positions;
const ring=(p,n,k)=>Array.from({length:n},(_,j)=>p.slice((n*k+j)*3,(n*k+j+1)*3));
const p=positions(parts,'Inner liner');
const variant=positions(flare.apply(parts,5),'Inner liner');
console.log(JSON.stringify([ring(positions(parts,'Tailor form'),52,4),
                            ring(p,80,0),ring(p,80,7),ring(variant,80,9)]));
"""
        body, lo, hi, variant = json.loads(subprocess.check_output(['node','-e',script],cwd=study.ROOT))
        self.assertTrue(all(p[1] == 0 for p in body))
        self.assertAlmostEqual(direct(body),study.perimeter(174,113,52))
        for a,b,c in zip(lo,hi,variant,strict=True):
            self.assertGreater(b[1],0)
            self.assertLess(a[1],0)
            self.assertEqual(a[::2],b[::2])
            self.assertEqual(c,[a[0],0,a[2]])
        self.assertAlmostEqual(direct(variant),study.perimeter(184,123,80))

    def test_exact_equality_and_signed_difference(self):
        xs = list(range(-2,18))
        stats = study.describe(xs)
        self.assertEqual([stats[k] for k in ['negative','zero','positive','recordedAtLeast']],[2,1,17,3])
        self.assertEqual(stats['medianSignedMm'],7.5)
        self.assertEqual(stats['p95AbsoluteMm'],16)
        waist = dict(waistWidth=200,waistDepth=200,waistCircumference=study.perimeter(110,110,80))
        result = study.compare([waist],80,10)
        self.assertEqual(result['polygon']['zero'],1)
        self.assertEqual(result['onlyPolygon'],1)

    def test_saved_comparison(self):
        data = json.loads(study.PLAN.with_name('summary.json').read_bytes())
        self.assertEqual(data['hashes'],study.sources())
        self.assertEqual(data['surveySha256'],{k:v[1] for k,v in study.forms.fit_study.FILES.items()})
        self.assertEqual(data['gridCells'],study.forms.source_grid()['distinct_pairs'])
        self.assertEqual((data['n'],data['fineVertices'],data['yMm']),(5428,4096,0))
        for name,n,offset in [('body',52,0),('liner',80,10)]:
            record = data[name]
            self.assertEqual((record['vertices'],record['offsetMm']),(n,offset))
            for key in ['polygon','fine']:
                s = record[key]
                self.assertEqual(s['recordedAtLeast'],s['negative']+s['zero'])
                self.assertEqual(s['recordedAtLeast']+s['positive'],data['n'])
                self.assertLessEqual(s['p95AbsoluteMm'],s['worstAbsoluteMm'])
            self.assertEqual(record['polygon']['recordedAtLeast']-record['fine']['recordedAtLeast'],
                             record['onlyPolygon']-record['onlyFine'])
            for field in ['medianSignedMm','meanAbsoluteMm','p95AbsoluteMm','worstAbsoluteMm']:
                self.assertLessEqual(abs(record['polygon'][field]-record['fine'][field]),
                                     record['maxDiscretizationDifferenceMm'])


if __name__ == '__main__':
    unittest.main()
