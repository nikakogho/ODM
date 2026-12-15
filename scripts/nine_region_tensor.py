"""Recover the lower tensor in the local body axes for two frozen mirrored regions."""
import argparse
from hashlib import sha256
import json
from math import cos, sin
from pathlib import Path

import numpy as np

from scripts.nine_lateral_split import ROOT, read, require

OUTPUT = 'project/nine-region-tensor.json'
REGIONS = {881:('project/nine-region.json','project/nine-region-mass.json'),
           725:('project/nine-region-trim.json','project/nine-trim-mass.json')}
CONTROL = {60:'project/nine-short-stock.json',120:'project/nine-stock-motion.json'}
MOTION = 'project/nine-region-motion.json'
MODELS = 'project/posture-path.json'


def sources():
    paths = [p for pair in REGIONS.values() for p in pair]+list(CONTROL.values())
    paths += [MOTION,MODELS,'scripts/nine_region_tensor.py','scripts/nine_region_mass.py',
              'scripts/nine_short_stock.py','scripts/nine_stock_motion.py','scripts/nine_weighted_cases.py',
              'scripts/timed_floor.py','simulation/src/odm_sim/stage08a_multibody_3d.py']
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in paths}


def check(x,y):
    np.testing.assert_allclose(x,y,atol=1e-10,rtol=0)


def inertia(second):
    return np.eye(3)*np.trace(second)-second


def point(r):
    return inertia(np.outer(r,r))


def principal(I):
    check(I,I.T)
    v = np.linalg.eigvalsh(I)
    require(0<v[0] and v[2]<=v[0]+v[1],'Impossible principal moments')
    return v.tolist()


def distribution(field,flat):
    # Local to upright is Rx(flat), so upright to local is its transpose.
    c,s = cos(flat),sin(flat)
    R = np.array([[1.,0,0],[0,c,-s],[0,s,c]])
    h = field['stepMm']/1000
    xyz = np.asarray(field['originMm'])/1000+h*(np.asarray(field['cells'])+field['offsets']+.5)
    require(np.max(xyz[:,0])<0 and field['originMm'][0]==0,'Expected left cells')
    centre = xyz.mean(axis=0)
    centre[0] = 0
    # Reflection cancels both x cross terms but preserves x squared.
    second = xyz.T@xyz/len(xyz)+np.eye(3)*h*h/12
    second[0,1:] = second[1:,0] = 0
    return R.T@centre,R.T@inertia(second)@R,R


def sample(row,field,model,base,original,trial):
    # Both baseline and trial store COM-to-hinge vectors. Work hinge-to-COM.
    M,stored,added = base['lowerKg'],row['storedKg'],row['addedKg']
    B = -np.array(base['lowerCentre'])
    P = -np.array([0.,*model['lower']])
    C,J,R = distribution(field,model['flat'])
    new = M+added
    G = (M*B+(stored+added)*C-stored*P)/new
    check(new,row['lowerKg'])
    check(1000*(R@G),[0.,*row['lowerMm']])
    check(1000*(R@P),[0.,*row['preMm']])
    # Fixed-hinge tensors. Remove only the stored share of the existing
    # point, add distribution and packaging once, then recenter once.
    before = np.diag(base['lowerInertia'])+M*point(B)
    transfer = (stored+added)*J-stored*point(P)
    local = before+transfer-new*point(G)
    native = np.array(base['lowerInertia'])*new/M
    native[0] = row['pitchKgM2']
    check(local[0],[native[0],0.,0.])
    if len(field['cells'])==881:
        check(native,trial['lowerInertia'])
        check(-G,trial['lowerCentre'])
    # Alternative diagonal starting assumption before the 50 to 10 m
    # reduction. Compute from scratch rather than subtracting twice.
    A = -np.array(original['lowerCentre'])
    removed = original['lowerKg']-M
    check(removed,3.28)
    check(M*B,original['lowerKg']*A-removed*P)
    earlier = np.diag(original['lowerInertia'])+original['lowerKg']*point(A)-removed*point(P)
    full = earlier+transfer-new*point(G)
    check(full.diagonal(),local.diagonal())
    return dict(kg=row['kg'],shape=row['shape'],dt=row['dt'],cellsPerSide=len(field['cells']),
                storedKg=stored,addedKg=added,lowerKg=new,lowerLocalM=G.tolist(),
                localKgM2=local.tolist(),principalKgM2=principal(local),nativeKgM2=native.tolist(),
                changeKgM2=(local-np.diag(native)).tolist(),from50KgM2=full.tolist(),
                from50PrincipalKgM2=principal(full),priorYzKgM2=float(full[1,2]-local[1,2]),
                measuredTensor=None)


def report():
    pins = sources()
    refs = read(MODELS)['cases']
    rows = []
    for r in read(MOTION)['rows']:
        kg,dt = r['kg'],r['dt']
        archive = read(CONTROL[kg])
        old, = [v for v in archive['control'] if v['dt']==dt]
        base, = [v for v in archive['rows'] if v['dt']==dt]
        model, = [v['model'] for v in refs if v['kg']==kg and v['profile']==r['shape']]
        for count,(path,layout) in REGIONS.items():
            field = read(path)
            row, = [v for v in read(layout)['rows'] if (v['kg'],v['dt'],v['addedKg'])==(kg,dt,.93)]
            require(len(field['cells'])==count and row['rawHash']==base['rawHash']==r['controlHash']
                    and row['storedKg']==r['frozen']['storedKg'],'Different snapshot or shape')
            rows.append(sample(row,field,model,base['body'],old['body'],r['trial']['body']))
    require(len(rows)==8 and pins==sources(),'Changed input')
    return dict(sources=pins,rows=rows,upperTensor=None,dynamics=None,physicalFit=None,
                scope='Lower COM in local body axes. Archived 10 m diagonal as primary baseline. '
                      'Alternate 50 m diagonal retains the earlier missing yz term. Only the '
                      '881-cell native diagonal is backed by a moving replay.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(result,fp,allow_nan=False,indent=2)
        fp.write('\n')
