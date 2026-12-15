"""Transfer static pose differences onto the measured 12 s descent start.

The original eye midpoint defines the fixed chart origin for both regions.
The increment is case minus the matched 881-cell centred root in that chart.
Translations are metres, lower Euler coordinates use Rz Ry Rx and the final
three coordinates are a relative rotation vector in lower-body axes. This
is a local perturbation convention, not an integrated approach to the hold.
"""
from hashlib import sha256

import numpy as np

from scripts import nine_descent_replay as replay, nine_spatial_sole as sole
from scripts import nine_trim_hold_3d as trim, nine_upper_tensor as upper

ROOT,read,require,flex = replay.ROOT,replay.read,replay.require,replay.flex


def sources():
    pins = replay.hold.laws.sources()
    for module in (sole,trim,trim.tensors,upper,replay):
        archive = read(module.OUTPUT)['sources']
        expected = module.sources()
        if module is replay:
            expected[replay.SOURCE] = sha256((ROOT/replay.SOURCE).read_bytes()).hexdigest()
        require(archive==expected,'Changed archive '+module.OUTPUT)
        for key,digest in archive.items():
            require(pins.setdefault(key,digest)==digest,'Conflicting source '+key)
        pins[module.OUTPUT] = sha256((ROOT/module.OUTPUT).read_bytes()).hexdigest()
    for key in ('scripts/nine_trim_descent_input.py','scripts/nine_hold_modes.py'):
        pins[key] = sha256((ROOT/key).read_bytes()).hexdigest()
    return pins


def setup(row,case,*,zero_yz=False):
    kg,dt,side = row['kg'],row['dt'],row['cellsPerSide']
    base = trim.select(trim.OUTPUT,kg,dt,881)
    control, = [c for c in base['cases'] if c['case']=='centred']
    source = trim.select(flex.STATES,kg,dt)
    top = source['samples']['top']
    f = row['frozen']
    require(case in row['cases'] and case['ok'] and case['segments']['ok'] and control['ok']
            and f['rawHash']==source['rawHash'] and f['floorHash']==source['floorHash']
            and all(f[k]==base['frozen'][k] for k in f if k!='com')
            and row['shape']==source['shape'],'Different starting hold')
    # Reuse the actual state and common contact, wall and line parameters.
    # The cancelled inventory also has zero moment. Only the original
    # centred root belongs in the legacy single-control adapter.
    y,p,origin,_,props = replay.setup(dict(base,cases=[control]))
    lower = trim.select(trim.tensors.OUTPUT,kg,dt,side)
    tensor, = [r for r in read(trim.UPPER)['rows']
               if (r['kg'],r['dt'],r['cellsPerSide'],r['case'])==(kg,dt,side,case['case'])]
    require(tensor['momentKgMm']==case['momentKgMm'] and
            tensor['lowerKg']==lower['lowerKg']==p.mL and tensor['upperKg']==p.mU,
            'Changed tensor case')
    centre = p.rU+np.array([.001*case['momentKgMm']/p.mU,0.,0.])
    trim.tensors.check(centre,tensor['upperLocalM'])
    trim.tensors.check(lower['lowerLocalM'],tensor['lowerLocalM'])
    trim.tensors.check(lower['localKgM2'],tensor['lowerKgM2'])
    p = p._replace(rL=np.array(lower['lowerLocalM']),rU=centre,
                   IL=np.array(lower['localKgM2']),
                   IU=np.array(tensor['upperZeroYzKgM2' if zero_yz else 'upperKgM2']))
    # Translate the eye midpoint and rotate its lever to the joint. A changed
    # lower mass centre must not translate the entire joint-relative drawing.
    dq = np.subtract(case['q'],control['q'])
    if np.any(dq):
        R = flex.rigid.rotation(dq[3:6])
        j = np.asarray(f['joint'])
        y[:3] += dq[:3]+(R-np.eye(3))@j
        a,b = top['q'][2:]
        pitch,yaw,roll = dq[3:6]
        q,mul = flex.orientation,flex.native.quat_mul
        low = mul(q([0.,0.,roll]),mul(q([0.,yaw,0.]),q([a+pitch,0.,0.])))
        y[3:7] = low
        y[7:11] = mul(low,q(dq[6:]+[b-a,0.,0.]))
    # Keep both measured world angular rates and lower COM velocity. The
    # solver advances the joint, so its velocity must use the new lever.
    if side!=881 or np.any(dq):
        arm = np.asarray(flex.native.quat_matrix(y[3:7]))@p.rL
        y[11:14] = np.array([0.,*top['v'][:2]])-np.cross(y[14:17],arm)
    return y,p,origin,sole.geometry(row['shape'],kg),props
