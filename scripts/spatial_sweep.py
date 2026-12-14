"""Compare uniform boxes with every reconstructed loose packing in the middle example."""
import argparse
from hashlib import sha256
import json
from math import ceil
from pathlib import Path

import numpy as np

from scripts import spatial_body as model

pack = model.depth.pack
ROOT = model.ROOT


def hashes():
    return {**model.hashes(),'scripts/spatial_sweep.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def loose_boxes(spacing):
    ref = model.read('project/pack-distribution.json')
    capacity = tuple(model.read('project/block-fit.json')['smallest']['mm'])
    rows = pack.volume.entries()
    weights = np.array([r['mass_kg'] for r in rows])
    items = [tuple(ceil(v) for v in dims) for dims in pack.volume.sizes(rows)]
    if spacing!=ref['halfSpacingMm'] or ref['sources']!=pack.study.hashes():
        raise ValueError('New geometry')
    means,covs = [],[]
    for a,b in pack.study.partitions(items,weights,capacity):
        left = pack.study.one_bin(items,capacity,a)
        if not left:
            continue
        right = pack.study.one_bin(items,capacity,b)
        if not right:
            continue
        placed = [(i,s,box) for s,group in enumerate((left,right)) for i,box in group]
        pack.fit.verify(items,capacity,placed)
        coords,_ = pack.positions(placed,capacity,spacing)
        centres = np.average(coords,axis=1,weights=weights)
        offset = coords-centres[:,None,:]
        cov = np.einsum('nki,nkj,k->nij',offset,offset,weights)
        for i,_,box in placed:
            lengths = np.subtract(box[3:],box[:3])[[2,1,0]]
            cov += np.diag(lengths**2/12)*weights[i]
        means.append(centres)
        covs.append(cov/weights.sum())
    centres,cov = np.concatenate(means),np.concatenate(covs)
    mass,z,spread = model.depth.placements()
    if (mass!=weights.sum() or len(z)!=4224 or not np.allclose(z,centres[:,2],atol=1e-9,rtol=0)
        or not np.allclose(spread,cov[:,2,2],atol=1e-8,rtol=0)):
        raise ValueError('Depth reconstruction differs')
    return mass,centres/1000,mass*model.inertia(cov/1e6)


def span(x):
    return [round(float(f(x)),6) for f in (np.min,np.max)]


def discrepancy(matrix):
    # Extreme ratio of full kinetic energy to energy using just the diagonal, minus one.
    d = np.sqrt(np.diagonal(matrix,axis1=-2,axis2=-1))
    return np.max(np.abs(np.linalg.eigvalsh(matrix/d[...,None,:]/d[...,None])-1),axis=-1)


def report():
    sources = hashes()
    profiles = model.profiles()
    middle, = [p for p in profiles if p['id']=='middle']
    mass,centres,tensors = loose_boxes(middle['halfSpacingMm'])
    if abs(mass-model.read('project/segment-inventory.json')['scenarios']['boxes']['upperKg'])>1e-8:
        raise ValueError('Changed box mass')
    rows = []
    for kg in model.depth.PEOPLE:
        cfg = model.configuration(kg)
        person = kg*(1-cfg['person']['lower_fraction'])
        old = np.asarray(cfg['body']['joint_to_upper_com_local_m'])
        unit = np.diag(np.square(cfg['body']['upper_radius_gyration_m']))
        c0,i0 = model.uniform(cfg,middle,'control')
        if not np.array_equal(c0,old) or not np.allclose(i0,unit*(person+mass),atol=1e-10,rtol=0):
            raise ValueError('Centred control changed')
        for origin in ('hip','waist'):
            c,i = model.uniform(cfg,middle,origin)
            mid = (np.asarray(middle[origin])-[0,0,model.GAP_MM])/1000
            cm,im = model.combine(person,old,unit*person,mass,mid+centres,tensors)
            shifts = np.stack([model.uniform(cfg,p,origin)[0]-old for p in profiles])
            ratios = discrepancy(im)
            rows.append(dict(kg=kg,origin=origin,uniformUpperShiftMm=((c-old)*1000).round(6).tolist(),
                uniformBodyShiftMm=((c-old)*(person+mass)/(kg+cfg['equipment']['mass_kg'])*1000).round(6).tolist(),
                uniformUpperInertia=i.round(9).tolist(),uniformMaxEnergyDifferencePct=round(float(discrepancy(i))*100,6),
                uniformProfilesRearMm=span(-1000*shifts[:,2]),looseRearMm=span(-1000*cm[:,2]),
                looseLateralMm=span(1000*cm[:,0]),looseMaxEnergyDifferencePct=span(100*ratios),
                looseNonDiagonal=int(np.count_nonzero(ratios>1e-10))))
    if sources!=hashes():
        raise ValueError('Inputs changed')
    return dict(sources=sources,profile=middle['id'],origins=['hip','waist'],gearGroupKg=round(mass,9),
                gapMm=model.GAP_MM,examples=len(profiles),variants=len(centres),rows=rows)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh output path')
    data = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(data,allow_nan=False,indent=2),file=stream)
