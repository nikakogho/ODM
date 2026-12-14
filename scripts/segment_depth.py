"""Necessary depth second-moment check for the upper-segment interpretation of the drawing."""
import argparse
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
import subprocess
import numpy as np
from scripts import segment_inventory as inventory, pack_uncertainty as pack, segment_cases as jobs

ROOT = inventory.ROOT
GAPS = (0,11,16,28)
PEOPLE = tuple(range(60,121,10))


def hashes():
    files = ('scripts/segment_depth.py','scripts/segment_depth.js','project/segment-inventory.json',
             'scripts/segment_cases.py','project/pack-uncertainty.json','scripts/pack_height.js',
             'scripts/pack_motion.js','desk/pack-size.js','desk/fixed.js','desk/carried.js',
             'simulation/src/odm_sim/e02_engineering_inputs.py')
    return {**inventory.hashes(),**pack.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def depth_variance(radii):
    x,y,z = (v*v for v in radii)
    if min(x+y-z,y+z-x,z+x-y)<0:
        raise ValueError('Impossible radii')
    return (x+y-z)/2


def available(total,group,variance,spread):
    if not 0<group<total or variance<0 or np.any(np.asarray(spread)<0):
        raise ValueError('Invalid mass or variance')
    # Total variance = within-group variance plus between-centre variance.
    # Give all remaining mass zero internal spread, the most permissive case.
    return (total-group)/group*(variance-group/total*spread)


def geometry():
    profiles = json.loads(subprocess.check_output(['node',str(ROOT/'scripts/segment_depth.js')]))
    if len(profiles)!=13 or len({p['id'] for p in profiles})!=13:
        raise ValueError('Changed examples')
    return profiles


def placements():
    # Reconstruct each verified loose placement using exactly the prior rotations.
    ref = json.loads((ROOT/'project/pack-distribution.json').read_bytes())
    stress = json.loads((ROOT/'project/pack-uncertainty.json').read_bytes())
    if ref['sources']!=pack.study.hashes() or stress['sources']!=pack.hashes():
        raise ValueError('Stale packing reports')
    capacity = tuple(json.loads((ROOT/'project/block-fit.json').read_bytes())['smallest']['mm'])
    rows = pack.volume.entries()
    items = [tuple(ceil(v) for v in d) for d in pack.volume.sizes(rows)]
    weights = np.array([v['mass_kg'] for v in rows])
    centres,variances = [],[]
    for a,b in pack.study.partitions(items,weights,capacity):
        left = pack.study.one_bin(items,capacity,a)
        if not left:
            continue
        right = pack.study.one_bin(items,capacity,b)
        if not right:
            continue
        placed = [(i,s,v) for s,part in enumerate((left,right)) for i,v in part]
        pack.fit.verify(items,capacity,placed)
        coords,_ = pack.positions(placed,capacity,ref['halfSpacingMm'])
        # Bin axis x becomes depth after turning. A uniform solid contributes width^2 / 12.
        internal = np.empty(len(rows))
        for i,_,box in placed:
            internal[i] = (box[3]-box[0])**2/12
        z = coords[:,:,2]
        mean = np.average(z,axis=1,weights=weights)
        between = np.average((z-mean[:,None])**2,axis=1,weights=weights)
        centres.extend(mean)
        variances.extend(between+np.average(internal,weights=weights))
    if len(centres)!=stress['choices'] or len(centres)!=ref['verified']*ref['orientations']:
        raise ValueError('Missing placements')
    return float(weights.sum()),np.asarray(centres),np.asarray(variances)


def read_body():
    _,_,refs,_,_ = jobs.primary.sources()
    body,inputs = None,{}
    for (kg,dt),ref in sorted(refs.items()):
        trace = json.loads((jobs.replay.peak.b.study.span_replay.TRACES/ref['trace_file']).read_bytes())
        jobs.replay.peak.b.study.span_replay.verify_trace(trace,ref)
        current = trace['inputs']['body']
        if body is None:
            body = current
        if body!=current or current['joint_to_upper_com_local_m'][2]!=0:
            raise ValueError('Different upper segment')
        inputs[ref['trace_file']] = ref['input_hash']
    if len(inputs)!=10:
        raise ValueError('Changed trace coverage')
    return body['upper_radius_gyration_m'],inputs


def report():
    before = hashes()
    ledger = inventory.report()
    if ledger!=json.loads((ROOT/'project/segment-inventory.json').read_bytes()):
        raise ValueError('Changed ledger')
    radii,inputs = read_body()
    variance = depth_variance(radii)*1e6
    profiles = geometry()
    depths = np.asarray([[v[k] for k in ('hip','waist')] for v in profiles])
    weight,centres,spreads = placements()
    if abs(weight-ledger['scenarios']['boxes']['upperKg'])>1e-7:
        raise ValueError('Different group mass')
    out = dict(sources=before,inputs=inputs,upperRadiiM=radii,depthVarianceMm2=round(variance,6),
               personLower=jobs.PLAN['personLower'],gearGroupKg=round(weight,9),profiles=profiles,
               placements=len(centres),centreRangeMm=[round(float(f(centres)),6) for f in (min,max)],
               minimumMidpointMm=round(float(depths.min()),6),cases=[])
    for person in PEOPLE:
        for label,scenario in ledger['scenarios'].items():
            total = (1-jobs.PLAN['personLower'])*person+scenario['upperKg']
            point = float(np.sqrt(available(total,weight,variance,0)))
            limit2 = available(total,weight,variance,spreads)
            # Local z increases toward the wearer, so a positive placement centre
            # permits a more rearward box midpoint at the same group displacement.
            if not np.all(limit2>=0) or centres.max()>=depths.min():
                raise ValueError('Review signed ranges')
            extent = np.sqrt(limit2)+centres
            checks = {}
            for gap in GAPS:
                mid = depths+gap
                meets = extent[:,None,None]>=mid[None,:,:]
                checks[str(gap)] = dict(midpointCount=int((mid<=point).sum()),
                    placementsPossibleAnywhere=int(meets.any(axis=(1,2)).sum()),
                    profileOriginsPossible=int(meets.any(axis=0).sum()),
                    bestShortfallMm=round(max(0,float(mid.min()-extent.max())),6))
            out['cases'].append(dict(personKg=person,assignment=label,upperTotalKg=round(total,9),
                pointLimitMm=round(point,6),bestUniformLimitMm=round(float(extent.max()),6),gaps=checks))
    if hashes()!=before:
        raise ValueError('Changed inputs')
    return out


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as f:
        print(json.dumps(result,indent=2,allow_nan=False),file=f)
