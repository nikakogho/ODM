"""Paired local tensors under explicit lateral electronics assumptions."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import nine_region_tensor as lower, nine_rows as layout

ROOT,read,require = lower.ROOT,lower.read,lower.require
OUTPUT = 'project/nine-upper-tensor.json'
BIAS = 'project/nine-bias-bounds.json'
CASES = dict(centred=(1.,1.,0.,0.,0.),nominal=(.8,1.2,0.,0.,65.8),
             reflected=(1.2,.8,0.,0.,-65.8),minimum=(.8,1.2,-50.,-50.,-34.2),
             maximum=(.8,1.2,50.,50.,165.8),cancelled=(.8,1.2,-32.9,-32.9,0.))


def sources():
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in (
        lower.OUTPUT,lower.MOTION,BIAS,'project/nine-boxes.json','scripts/nine_rows.py',
        'scripts/nine_region_tensor.py','scripts/nine_upper_tensor.py','scripts/nine_lateral.py')}


def reconstruct(trial,boxes):
    body = trial['body']
    M = body['upperKg']
    P = np.array(body['upperCentre'])
    native = np.diag(body['upperInertia'])
    kit = layout.geometry(trial['order'],trial['stepMm'])
    centre = np.array([r['centre'] for r in kit])/1000
    centre[:,2] -= trial['planeMm']/1000
    weights = np.array([r['kg'] for r in boxes])
    lower.check(centre[:,0]*1000,[r['xMm'] for r in boxes])
    lower.check(weights[2:4],[.8,1.2])
    lower.check([b['halfMm'] for b in boxes[2:4]],[50,50])
    lower.check(centre[2,1:],centre[3,1:])
    remaining = M-weights.sum()
    require(remaining>0,'Missing centred remainder')
    points = np.vstack([centre,[0.,.28,0.]])
    masses = np.append(weights,remaining)

    def translated(a,b,da,db):
        m,X = masses.copy(),points.copy()
        m[2:4] = [a,b]
        X[2:4,0] += np.array([da,db])/1000
        G = (m@X)/M
        lower.check(m.sum(),M)
        lower.check(G[1:],P[1:])
        second = X.T@(m[:,None]*X)-M*np.outer(G,G)
        inertia = lower.inertia((second+second.T)/2)
        return G,inertia

    # Equal electronics masses at the same opposing radii preserve the
    # original diagonal contribution about the hinge and give zero x moment.
    G,J = translated(*CASES['centred'][:4])
    lower.check(G,P)
    residual = np.diag(np.diag(native-J))
    lower.principal(residual)
    lower.principal(native-J)
    upper = {}
    for case,(a,b,da,db,moment) in CASES.items():
        g,shifted = translated(a,b,da,db)
        lower.check(g[0]*M*1000,moment)
        g[0] = moment/1000/M
        full = residual+shifted
        alternate = native-J+shifted
        if moment==0:
            full[0,1:] = full[1:,0] = 0
            alternate[0,1:] = alternate[1:,0] = 0
        lower.check(full[0,0],native[0,0])
        lower.check(alternate[1,2],0.)
        upper[case] = dict(case=case,momentKgMm=moment,upperKg=M,upperLocalM=g.tolist(),
                           upperKgM2=full.tolist(),upperZeroYzKgM2=alternate.tolist(),
                           principalKgM2=lower.principal(full),
                           zeroYzPrincipalKgM2=lower.principal(alternate))
    # The entire upper centre stays between the two x intervals. The
    # transverse diagonal derivative is 2*m_i*(x_i - Gx). The inward
    # corner therefore minimizes both entries and the outward maximizes.
    require(max(abs(r['upperLocalM'][0]) for r in upper.values())<.1145,'Check extrema')
    extremes = [residual+translated(.8,1.2,t,-t)[1] for t in (50.,-50.)]
    for matrix in extremes:
        lower.principal(matrix)
    def interval(j):
        return sorted(upper[k]['upperKgM2'][0][j] for k in ('minimum','maximum'))
    limits = dict(diagonalKgM2=[v.diagonal().tolist() for v in extremes],xyKgM2=interval(1),
                  xzKgM2=interval(2),yzKgM2=float(J[1,2]),remainingKg=float(remaining),
                  residualDiagonalKgM2=residual.diagonal().tolist())
    return upper,limits


def report():
    pins = sources()
    side = read(BIAS)
    require(read(lower.OUTPUT)['sources']==lower.sources(),'Stale lower input')
    lower.check(side['groups']['electronics']['intervalKgMm'],[-34.2,165.8])
    rows,limits = [],[]
    for r in read(lower.MOTION)['rows']:
        key = dict(kg=r['kg'],dt=r['dt'],shape=r['shape'])
        upper,bounds = reconstruct(r['trial'],side['boxes'])
        limits.append(dict(**key,**bounds))
        for count in (881,725):
            lo, = [v for v in read(lower.OUTPUT)['rows'] if v['cellsPerSide']==count and
                   all(v[k]==x for k,x in key.items())]
            lower.check(lo['lowerKg']+upper['nominal']['upperKg'],r['trial']['body']['totalKg'])
            for values in upper.values():
                rows.append(dict(**key,cellsPerSide=count,lowerLocalM=lo['lowerLocalM'],
                                 lowerKg=lo['lowerKg'],lowerKgM2=lo['localKgM2'],**values))
    require(len(rows)==48 and pins==sources(),'Changed comparison')
    return dict(sources=pins,rows=rows,limits=limits,measuredTensor=None,dynamics=None,
                scope='Conditional upper points plus fixed residual intrinsic inertia. '
                      'Vectors are hinge to COM, tensors about COM in local axes. '
                      'Electronics x bounds only at 0.8 and 1.2 kg. Reflected control exchanges masses.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as f:
        json.dump(result,f,allow_nan=False,indent=2)
        f.write('\n')
