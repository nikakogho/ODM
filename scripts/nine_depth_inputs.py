"""Pair survey dimensions with the frozen rear plane in memory. Export aggregates only."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import subprocess
from unittest.mock import patch

from scripts import nine_depth_fit as fit

ROOT, read, require, pilot = fit.ROOT, fit.read, fit.require, fit.pilot
rig = pilot.survey.rig
OUTPUT = 'project/nine-depth-inputs.json'
FIELDS = dict(footMm='footlength', heelBreadthMm='heelbreadth', footBreadthMm='footbreadthhorizontal',
              ballMm='balloffootlength', ankleHeightMm='lateralmalleolusheight',
              kneeHeightMm='lateralfemoralepicondyleheight', trochanterHeightMm='trochanterionheight',
              waistHeightMm='waistheightomphalion')

WORKER = r"""
const fs=require('node:fs'), boxes=require('./scripts/nine_boxes');
const {standing}=require('./desk/thigh-choice'), {feet}=require('./scripts/sole_mesh');
const tasks=JSON.parse(fs.readFileSync(0,'utf8'));
function measure(foot){
  const floorMm=Math.min(...foot.map(v=>v[1]));
  const depths=foot.filter(v=>v[1]===floorMm).map(v=>v[2]);
  const all=foot.map(v=>v[2]);
  return {floorMm,heelMm:-Math.min(...depths),toeMm:Math.max(...depths),
          outlineMm:Math.max(...all)-Math.min(...all)};
}
process.stdout.write(JSON.stringify(tasks.map(p=>{
  const [a,b]=feet(p,64).map(measure);
  if(Object.keys(a).some(k=>Math.abs(a[k]-b[k])>1e-7))throw Error('Asymmetric feet');
  return {planeMm:boxes.setting(p)+10, lower:standing(p).change, drawing:a};
})));
"""


def sources():
    pin = fit.sources()
    require(read(fit.OUTPUT)['sources'] == pin, 'Changed drawing comparison')
    files = (fit.OUTPUT, 'scripts/nine_depth_inputs.py', 'scripts/sole_mesh.js',
             'scripts/fit_study.py', 'scripts/adjustment_study.py', 'project/adjustment.json')
    return {**pin, **{k: sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def dimensions(raw):
    return {k: int(raw[v]) if raw.get(v) and int(raw[v]) > 0 else None for k,v in FIELDS.items()}


def paired():
    """Same order as #494. Never serialize the returned personal measurements."""
    old = read(fit.OUTPUT)
    measure = rig.measure
    # Extend the existing parser before sampling so both sets of fields come
    # from the exact same record, without joining by an identifier or a rank.
    def extended(raw):
        return dict(measure(raw), extra=dimensions(raw))
    with patch.object(rig, 'measure', extended):
        population = pilot.survey.survey()
    require(len(population) == old['eligible'] == 5428 and pilot.SEED == old['seed'],
            'Changed survey or selection')
    selected = [population[i] for i in pilot.indices(len(population))]
    profiles = [{k:r[k] for k in rig.MM} for r in selected]
    geometry = json.loads(subprocess.check_output(['node','-e',WORKER], cwd=ROOT, text=True,
                                                 input=json.dumps(profiles), timeout=120))
    require(len(geometry) == len(selected) == old['drawings'] == 64 and old['standingFailures'] == 0
            and sum(g['lower'] for g in geometry) == old['changedLower']
            and Counter(str(g['planeMm']) for g in geometry) == old['adjustedMmCounts'],
            'Frozen adjustment choices changed')
    return [dict(kg=r['mass']/10, profile=p, **r['extra'], **g)
            for r,p,g in zip(selected, profiles, geometry, strict=True)]


def stats(values):
    valid = [v for v in values if v is not None]
    return dict(n=len(valid), missing=len(values)-len(valid), min=min(valid, default=None),
                median=median(valid) if valid else None, max=max(valid, default=None))


def aggregate(rows):
    planar = Counter(str(r['planeMm']) for r in rows)
    fields = {k:stats([r[k] for r in rows]) for k in ('kg','planeMm',*FIELDS)}
    fields.update({k:stats([r['profile'][k] for r in rows]) for k in rig.MM})
    bands = []
    for lo,hi in ((60,80),(80,100),(100,120)):
        subset = [r for r in rows if lo <= r['kg'] < hi or (r['kg'] == hi == 120)]
        bands.append(dict(lowerKg=lo, upperKg=hi, upperInclusive=hi==120, n=len(subset),
                          atMost155=sum(r['planeMm'] <= 155 for r in subset),
                          at160=sum(r['planeMm'] == 160 for r in subset),
                          atLeast165=sum(r['planeMm'] >= 165 for r in subset)))
    drawing = {k:stats([r['drawing'][k] for r in rows]) for k in ('heelMm','toeMm','floorMm','outlineMm')}
    for r in rows:
        require(60 <= r['kg'] <= 120, 'Invalid measured mass')
        scale = r['profile']['stature']/640
        require(all(abs(r['drawing'][k]-factor*scale)<1e-7
                    for k,factor in (('heelMm',25),('toeMm',55),('outlineMm',88))),
                'Drawing dimensions changed')
    delta = [r['footMm']-r['drawing']['outlineMm'] if r['footMm'] is not None else None for r in rows]
    return dict(drawings=len(rows), adjustedMmCounts=dict(sorted(planar.items())),
                changedLower=sum(r['lower'] for r in rows),
                massEndpoints={str(k):sum(r['kg']==k for r in rows) for k in (60,120)},
                massBands=bands, dimensions=fields, drawing=drawing,
                footMinusOutlineMm=stats(delta),
                footLongerThanOutline=sum(v is not None and v>0 for v in delta))


def report():
    pin = sources()
    data = aggregate(paired())
    require(pin == sources(), 'Changed inputs')
    return dict(sources=pin, revision=rig.fit_study.REVISION, eligible=5428, seed=pilot.SEED,
                unitSource='https://www.openlab.psu.edu/datasets/ansur2/',
                units='Measured weightkg divided by ten gives kg. Linear measurements are in mm.',
                surveyFields=FIELDS, **data,
                scope='Each drawing keeps its own survey mass, dimensions and standing depth. '
                      'Drawing heel and toe are reaches from joint depth. Floor is signed height '
                      'relative to the drawing joint. Foot length is compared with the whole outline, '
                      'not the contact interval. Landmark heights are not segment lengths.',
                missing=['Horizontal ankle-to-heel position', 'Loaded sole contact outline',
                         'Body segment masses and centres of mass', 'Joint registration to the frame'],
                balance=None, physicalFit=None, populationCoverage=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = report()
    with args.output.open('x', encoding='utf8', newline='\n') as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write('\n')
