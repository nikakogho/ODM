"""Check whether rising support share requires increasing or decreasing paid length."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import slip_path as study

path,read,ROOT,require = study.path,study.read,study.ROOT,study.require
h,V = path.h,path.V
OUTPUT = 'project/entry-length.json'


def sources():
    require(read(study.OUTPUT)['sources']==study.sources(),'Changed contact paths')
    return {**study.sources(),study.OUTPUT:sha256((ROOT/study.OUTPUT).read_bytes()).hexdigest(),
            'scripts/entry_length.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def measure(m,q,f,cable,dx):
    ey,ez = study.slip.turn(m.eye,q['lower'])
    vertical = m.anchor[0]-q['y']-ey
    normal = m.anchor[1]-q['z']-ez
    chord = (dx*dx+vertical*vertical+normal*normal)**.5
    tension = f*m.weight*chord/(2*vertical)
    length = (chord-tension/cable['termination_stiffness_n_per_m'])/(1+tension/cable['ea_n'])
    require(0<length<=cable['available_length_each_m'],'Outside model length')
    return float(length),float(tension),float(chord)


def check_lines(scene,state,eyes,ports,q,measurements):
    a = scene.i21.a5b
    zero = (0.,0.,0.)
    pl = (0.,q['y'],q['z'])
    ql,qu = path.quaternion(q['lower']),path.quaternion(q['upper'])
    hinge = V.add(pl,V.rotate(ql,a.body.lower_com_to_joint_local_m))
    pu = V.add(hinge,V.rotate(qu,a.body.joint_to_upper_com_local_m))
    y = V._pack(pl,ql,zero,zero,pu,qu,zero,zero)
    length,tension,chord = measurements
    errors = []
    for side in ['left','right']:
        runtime = state.projectiles[side]
        runtime.paid_length_m = length
        line = ports.line_state(a,side,y,runtime)
        require(abs(line['radial'])<1e-10 and abs(line['payout'])<1e-10 and
                abs(chord-line['chord'])<1e-8,'Not a static line')
        errors.append(abs(line['tension']-tension))
    require(max(errors)<1e-4,'Line force mismatch')
    return max(errors)


def stats(values):
    a = np.array(values)
    mm = a[:,0]*1000
    delta = np.diff(mm)
    peak = int(np.argmax(mm))
    return dict(startMm=float(mm[0]),endMm=float(mm[-1]),maxMm=float(mm[peak]),
                peakAt=peak/(len(mm)-1),payoutMm=float(delta[delta>0].sum()),
                takeupMm=float(-delta[delta<0].sum()),largestStepMm=float(abs(delta).max()),
                maxDrawupMm=float(np.max(mm-np.minimum.accumulate(mm))),
                maxDrawdownMm=float(np.max(np.maximum.accumulate(mm)-mm)),
                chordChangeMm=float(1000*(a[-1,2]-a[0,2])),elasticMm=float(1000*(a[-1,2]-a[-1,0])),
                maxTensionN=float(a[:,1].max()),minimumTensionStepN=float(np.diff(a[:,1]).min()))


def case(original,cfg,feet,m,ref):
    kg,mu = ref['kg'],ref['mu']
    R = path.pitch.floor.frame.registration(kg)[0]
    dyn,state,eyes,_ = h.run.inputs.adapt(*original,cfg)
    scene = path.base.replace(dyn.i22b,wall_stiffness_n_per_m=dyn.i22b.wall_stiffness_n_per_m*path.base.PLAN['ratio'])
    ports = h.run.inputs.energy.PhysicsPorts(eyes,'consistent')
    line = ports.line_state(scene.i21.a5b,'left',state.body_state_26,state.projectiles['left'])
    dx = line['attachment'][0]-eyes[0][0]
    result = dict(kg=kg,profile=ref['profile'],mu=mu)
    checks = []
    for k,n in zip(('coarse','fine'),study.STEPS):
        rows = list(study.slip.solve(m,mu,n))
        require(study.summary(m,rows)==ref[k],'Different pose sequence')
        values = []
        for i,q in enumerate(rows):
            values.append(measure(m,q,i/n,cfg['cable'],dx))
            if k=='coarse':
                e = check_lines(scene,state,eyes,ports,q,values[-1])
                audit = path.validate(scene,state,eyes,feet,R,q,i/n,q['horizontal'])
                checks.append([e,*audit])
        result[k] = stats(values)
        if k=='fine':
            result['trace'] = [[i,round((values[i][0]-values[0][0])*1000,6),
                                round(values[i][1],6)] for i,_ in ref['trace']]
    result['errors'] = dict(zip(['lineN','linear','angular','jointNm','wallUse'],np.max(checks,axis=0).tolist()))
    return result


def report():
    identity = sources()
    shapes = path.pitch.floor.shapes()
    original = path.prior.hold.reference()[:3]
    models = {(r['kg'],r['profile']):path.pitch.Model(**r['model']) for r in read(path.OUTPUT)['cases']}
    rows = []
    with h.run.replay.inputs() as dirs:
        for ref in read(study.OUTPUT)['cases']:
            kg,name = ref['kg'],ref['profile']
            cfg = h.config(dirs['reference'],kg,.001)
            rows.append(case(original,cfg,np.array(shapes[name]['dense'])/1000,models[kg,name],ref))
            print(kg,name,ref['mu'],flush=True)
    require(sources()==identity,'Changed inputs')
    return dict(sources=identity,cases=rows)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,separators=(',',':'),allow_nan=False)
        stream.write('\n')
