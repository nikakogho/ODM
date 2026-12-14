"""Compare provisional harness landmarks and pivots using the existing guided climbs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import guided_fit as g

OUTPUT = 'project/waist-datum.json'
BODY = 'simulation/scenarios/stage_08a_multibody_3d.json'
HARNESS = 'simulation/scenarios/stage_09a_harness_geometry_3d.json'
REFERENCE = 'simulation/scenarios/e02_supported_reference.json'
PROTOCOL = 'work/fit-forms-v1/protocol.json'
PROFILES = 'project/rig-profiles.json'


def sources():
    g.require(g.READ(g.OUTPUT)['sources']==g.sources(),'Guided climb inputs changed')
    paths = [BODY,HARNESS,REFERENCE,PROTOCOL,PROFILES,'desk/rig-model.js',
             'scripts/waist_datum.py',g.OUTPUT,g.a.OUTPUT]
    return {p:sha256((g.ROOT/p).read_bytes()).hexdigest() for p in paths}


def neutral():
    body,model = g.READ(BODY)['body'],g.READ(HARNESS)
    centres = {'lower_body':-np.array(body['lower_com_to_joint_local']['value']),
               'upper_body':np.array(body['joint_to_upper_com_local']['value'])}
    def height(node):
        frame = model['harness_frames'][node['frame']]
        g.require(frame['orientation_parent_local']['value']==[1,0,0,0],'Rotated frame')
        v = np.array(node['normalized_position']['value'])*frame['fit_half_dimensions']['value']
        return 1000*(centres[frame['parent_body']]+frame['origin_parent_local']['value']+v)[1]
    def level(name,count):
        ys = [height(v) for k,v in model['harness_nodes'].items() if name in k]
        g.require(len(ys)==count and np.ptp(ys)<1e-8,'Changed landmark')
        return round(ys[0],6)
    return [level('waist_',4),level('chest_',4),level('_shoulder',2)]


def drawings():
    js = """
    const m=require('./desk/rig-model'),profiles=require('./project/rig-profiles.json').profiles;
    console.log(JSON.stringify(profiles.map(p=>{
      const s=m.shape(p,m.standing()),zones=m.figure(s,32).zones;
      function band(name){
        const pos=zones.find(z=>z.name===name).positions;
        return (pos[3*32+1]+pos[3*64+1])/2;
      }
      return [band('Waist'),band('Chest'),...s.sides.map(side=>side.arm.o[1])]
        .map(y=>(y-s.spine.o[1])*p.stature/640);
    })));
    """
    values = json.loads(subprocess.check_output(['node','-e',js],cwd=g.ROOT,text=True))
    levels = neutral()
    rows = {}
    for p,y in zip(g.READ(PROFILES)['profiles'],values,strict=True):
        np.testing.assert_allclose(y[1:],[p['chestHeight'],p['shoulderHeight'],p['shoulderHeight']],atol=1e-8)
        shift = levels-np.array(y[:3])
        rows[p['id']] = dict(drawnMm=np.round(y[:3],5).tolist(),shiftMm=shift.round(5).tolist(),
                             minWorstMm=round(float(np.ptp(shift)/2),5))
    g.require(len(rows)==13,'Changed drawings')
    return rows


def mismatch(displacement,frames):
    # The upper basis vectors are rows in drawing coordinates. Invert with transpose.
    points = np.array([f['upper'] for f in frames])@displacement
    distances = np.linalg.norm(points-points[0],axis=1)
    return float(max(distances)),frames[int(np.argmax(distances))]['t']


def report(original,folder):
    identity = sources()
    ref = g.READ(REFERENCE)
    eye = np.mean([ref['geometry'][s+'_eye_lower_local_m'] for s in ('left','right')],axis=0)
    joint = np.array(ref['body']['lower_com_to_joint_local_m'])
    old = 1000*(eye-joint)
    rotations = {kg:g.fit.rotation(g.a.base.trial.prior.reference(original,kg)[0]) for kg in (60,120)}
    runs = []
    for run,expected in zip(g.prepare(original,folder)['cases'],g.READ(g.OUTPUT)['runs'],strict=True):
        row = {k:run[k] for k in ('kg','sign','dt')}
        frames = run['frames']
        g.require(all(expected[k]==v for k,v in row.items()) and len(frames)==expected['observations'],
                  'Unexpected replay')
        d = -np.array(run['offset'])
        np.testing.assert_allclose(d,old@rotations[run['kg']],atol=1e-6,rtol=0)
        np.testing.assert_allclose(-d,expected['offset'],atol=1e-6,rtol=0)
        error,t = mismatch(d,frames)
        runs.append(dict(**row,observations=len(frames),earlierPeakMm=round(error,6),peakS=t,
                         sharedPeakMm=mismatch(np.zeros(3),frames)[0]))
    rows = drawings()
    g.require(identity==sources(),'Inputs changed')
    return dict(sources=identity,heights=['waist band','chest band','shoulder'],
                neutralMm=neutral(),oldEyeFromJointMm=old.round(6).tolist(),profiles=rows,runs=runs)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ['original','folder','output']:
        parser.add_argument('--'+key,required=True,type=Path)
    args = parser.parse_args()
    result = report(args.original,args.folder)
    with args.output.open('x',encoding='utf-8',newline='\n') as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
        fp.write('\n')
