"""Sample sole clearances in the archived unoccupied 30 kg climb and return."""
import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import guided_fit as guide, return_trip as trip

ROOT,READ,require = trip.ROOT,trip.READ,trip.require
OUTPUT = 'project/sole-return.json'
JS = 'scripts/sole_mesh.js'
EPS = 1e-6  # mm, only to classify numerical zero
PLAN = dict(kg=[60,120],steps=[.0005,.00025],equipmentKg=30,alignment=['joint','waist'],
            legPose='standing fixed to lower segment',mesh=[32,64],zeroToleranceMm=EPS)


def sources():
    require(READ(guide.OUTPUT)['sources']==guide.sources() and READ(trip.OUTPUT)['sources']==trip.sources(),
            'Changed alignment or movement reference')
    return {**guide.sources(),**trip.sources(),**{p:sha256((ROOT/p).read_bytes()).hexdigest()
            for p in [guide.OUTPUT,trip.OUTPUT,JS,'scripts/sole_return.py','desk/guided-view.js','scripts/contact_rows.py']}}


def motion(original,folder,row):
    person,dt = row['kg'],row['dt']
    raw = READ(folder/f'{person}-0-{round(dt*1e6)}.json')['raw']
    require(row['passed'] and all(trip.low.DIGEST(raw[k])==row[h] for k,h in
            [('frames','framesHash'),('inputs','inputHash'),('samples','sensorsHash')])
            and raw['inputs']['equipment']==dict(mass_kg=30.,lower_fraction=.2)
            and all(s['ground_normal_n']==0 for s in raw['samples']),'Changed trip')
    ref,_ = guide.a.base.trial.prior.reference(original,person)
    R = guide.fit.rotation(ref)
    origin = np.array(ref['body_state_26'][:3])
    centre = np.mean([ref['lines'][s]['eye_m'] for s in ['left','right']],axis=0)
    hinge = np.array(raw['inputs']['body']['lower_com_to_joint_local_m'])
    ground = READ(guide.SCENE)['ground_contact']['plane_y']['value']
    preview = READ(guide.OUTPUT)['preview'][str(person)]
    np.testing.assert_allclose((origin+hinge@R-centre)*1000,preview['offset'],atol=1e-7,rtol=0)
    frames = raw['frames']
    t = np.array([f['elapsed_s'] for f in frames])
    require(t[0]==0 and t[-1]==row['endS'] and np.diff(t).min()>0 and np.diff(t).max()<.020001,
            'Missing or duplicate body sample')
    lower = np.array([f['body_state_26'][:3] for f in frames])
    B = np.array([guide.fit.rotation(f) for f in frames])
    W = R.T@B
    up = W[:,:,1]
    joint = lower+hinge@B
    waist = lower+(centre-origin)@W
    np.testing.assert_allclose(joint,waist+np.array(preview['offset'])@W/1000,rtol=0,atol=1e-9)
    np.testing.assert_allclose(lower,[f['lower_com_m'] for f in frames],rtol=0,atol=1e-9)
    np.testing.assert_allclose(waist[:,None,:]+np.array(preview['high'])@W/1000,
        [[f['lines'][s]['eye_m'] for s in ['left','right']] for f in frames],rtol=0,atol=1e-9)
    mass = np.array([f['com_m'][1] for f in frames])*1000
    np.testing.assert_allclose(mass[-1]-mass[0],row['returnErrorMm'],atol=1e-6,rtol=0)
    return t,up,W[:,:,2],dict(joint=1000*(joint[:,1]-ground),waist=1000*(waist[:,1]-ground)),mass-mass[0]


def vertices(up,feet):
    points = np.asarray(feet)
    require(points.ndim==3 and points.shape[0]==2 and points.shape[2]==3,'Expected both feet')
    return np.einsum('td,svd->stv',up,points).min(axis=2)


def crossing(t,y,start):
    # First positive to nonpositive sampled change. Never extrapolate a landing time.
    hits = np.flatnonzero((t[1:]>=start)&(y[:-1]>EPS)&(y[1:]<=EPS))
    if not len(hits):
        return None
    i = int(hits[0])
    return [float(t[i]),float(t[i+1])]


def summary(t,y,return_s):
    i = int(np.searchsorted(t,return_s))
    delta = y-y[0]
    pre = int(np.argmin(delta[:i]))
    post = int(i+np.argmin(delta[i:]))
    return dict(startMm=float(y[0]),lowestGroundMm=float(min(y)),
                beforeMm=float(delta[pre]),beforeS=float(t[pre]),returnMm=float(delta[post]),
                lowestS=float(t[post]),endMm=float(delta[-1]),atReturnStartMm=float(delta[i]),
                firstBelowS=next((float(t[j]) for j in np.flatnonzero(delta<-EPS)),None),
                crossS=crossing(t,delta,return_s),groundCrossS=crossing(t,y,return_s),
                crossings=int(np.sum((t[1:]>=return_s)&(delta[:-1]>EPS)&(delta[1:]<=EPS))))


def outline(points,forward,up,base):
    # Side view of the lower foot for a straight, symmetric trajectory.
    # Draw the ends of each ring. Only translation along the floor is removed.
    rings = np.asarray(points).reshape(6,-1,3)
    require(abs(forward[0])<1e-8 and abs(up[0])<1e-8,'Oblique view needs a full projection')
    front = [r[np.argmax(r@forward)] for r in rings]
    rear = [r[np.argmin(r@forward)] for r in rings[::-1]]
    shape = np.asarray(front+rear)
    z,y = shape@forward,shape@up+base
    z -= (z.min()+z.max())/2
    require(abs(y.min()-(points@up+base).min())<1e-6,'Projected edge lost the lowest point')
    return np.round(np.stack((z,y),axis=1),5).tolist()


def pose_check(t,up,forward,base,feet,shape,return_s):
    # Compare held leg directions during descent against one unchanged floor
    # through the lowest standing vertex at the beginning of the whole trip.
    floor = base[0]+min(feet[:,0])
    active = np.flatnonzero(t>=return_s)
    clock = t[active]
    outlines,alternatives = {},{}
    require(len(shape['offsets'])==16,'Unexpected pose library')
    for name,shift in {'stand':np.zeros((2,3)),**shape['offsets']}.items():
        soles = base[active]+feet[:,active]+np.asarray(shift)@up[active].T-floor
        clearance = soles.min(axis=0)
        entry = crossing(clock,clearance,return_s)
        lowest = int(np.argmin(clearance))
        require(clearance[0]>0,'Contact already at descent start')
        alternatives[name] = dict(minimumMm=float(clearance[lowest]),lowestS=float(clock[lowest]),
                                  crossS=entry,endMm=float(clearance[-1]),
                                  feetBelow=int(np.sum(soles.min(axis=1)<-EPS)))
        if name in ['stand','left-step']:
            j = int(np.argmin(soles[:,lowest]))
            i = active[lowest]
            points = np.asarray(shape['dense'][j])+shift[j]
            outlines[name] = outline(points,forward[i],up[i],base[i]-floor)
    return alternatives,outlines


def analyze(original,folder,r,shapes):
    t,up,forward,origins,mass = motion(original,folder,r)
    result = {k:r[k] for k in ('kg','dt','returnS','topS','endS','framesHash','sensorsHash')}
    result.update(n=len(t),centre=summary(t,mass,r['returnS']),profiles={})
    for name,shape in shapes.items():
        viewer,dense = [vertices(up,shape[k]) for k in ('viewer','dense')]
        pair = {}
        for key,base in origins.items():
            sole = base+dense.min(axis=0)
            reference = base+viewer.min(axis=0)
            data = summary(t,sole,r['returnS'])
            data.update(meshDifferenceMm=float(np.max(abs(sole-reference))),
                        leftRightGapMm=float(np.max(abs(dense[0]-dense[1]))),
                        viewerCrossS=crossing(t,reference-reference[0],r['returnS']))
            pair[key] = data
        alternatives,outlines = pose_check(t,up,forward,origins['joint'],dense,shape,r['returnS'])
        require(alternatives['stand']['crossS']==pair['joint']['crossS']
                and abs(alternatives['stand']['minimumMm']-pair['joint']['returnMm'])<1e-8,
                'Standing check changed')
        pair['poses'] = alternatives
        if r['dt']==min(PLAN['steps']):
            pair['outlines'] = outlines
        result['profiles'][name] = pair
    return result


def report(original,folder):
    identity = sources()
    shapes = json.loads(subprocess.check_output(['node',JS],cwd=ROOT))
    require(len(shapes)==13,'Drawing set changed')
    refs = READ(trip.OUTPUT)
    require(all(p['passed'] for p in refs['pairs']),'Unmatched original steps')
    rows = [analyze(original,folder,r,shapes) for r in refs['rows']]
    require(len(rows)==4 and {(r['kg'],r['dt']) for r in rows}==set(product(PLAN['kg'],PLAN['steps']))
            and identity==sources(),'Incomplete motion grid')
    return dict(sources=identity,plan=PLAN,rows=rows)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['original','folder','output']:
        parser.add_argument('--'+name,required=True,type=Path)
    args = parser.parse_args()
    result = report(args.original,args.folder)
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
