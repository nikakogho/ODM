"""Paired static and fixed-payout mode comparison at the 881-cell 12 s references."""
from hashlib import sha256
import json
import numpy as np

from scripts import nine_hold_modes as modes, nine_bias_bounds as bounds

flex,tensors,tangent = modes.flex,modes.tensors,modes.tangent
ROOT,read,require = flex.ROOT,flex.read,flex.require
OUTPUT = 'project/nine-trim-hold-3d.json'
UPPER = 'project/nine-upper-tensor.json'
CASES = ('centred','nominal','reflected','minimum','maximum','cancelled')


def select(path,kg,dt,side=None):
    row, = [v for v in read(path)['rows'] if (v['kg'],v['dt'])==(kg,dt)
            and (side is None or v['cellsPerSide']==side)]
    return row


def biases():
    data = read(bounds.OUTPUT)
    m = data['nominalKgMm']
    limits = data['groups']['electronics']['intervalKgMm']
    values = [0.,m,-m,*limits,0.]
    expected = [0.,65.8,-65.8,-34.2,165.8,0.]
    tensors.check(values,expected)
    return dict(zip(CASES,expected,strict=True))


def frozen_for(kg,dt,cellsPerSide):
    """Use the same reference eye frame and change only the lower centre."""
    f = select(flex.OUTPUT,kg,dt)['frozen']
    old = select(tensors.OUTPUT,kg,dt,881)
    new = select(tensors.OUTPUT,kg,dt,cellsPerSide)
    require(all(old[k]==new[k] for k in ('lowerKg','storedKg','addedKg','shape'))
            and f['shape']==old['shape'],'Changed allocation')
    tensors.check(new['lowerKg']+f['upperMass'],f['totalKg'])
    def centre(row):
        return f['joint']+(row['lowerKg']*(flex.rx(f['lowerRad'])@row['lowerLocalM'])
                  +f['upperMass']*np.asarray(f['upperArm']))/f['totalKg']
    tensors.check(centre(old),f['com'])
    if cellsPerSide!=881:
        f = dict(f,com=centre(new).tolist())
    return f


def equilibrium(f,case,bias):
    result = flex.solve(f,bias)
    segments = flex.segment_check(f,result)
    if result['ok'] and not segments['ok']:
        result.update(ok=False,stop='Segment residual')
    return dict(result,case=case,segments=segments)


def solve_hold(kg,dt,cellsPerSide,case):
    """Return equilibrium in the nine original coordinates, including stop details."""
    return equilibrium(frozen_for(kg,dt,cellsPerSide),case,biases()[case])


def compare(case,baseline):
    if not (case['ok'] and baseline['ok']):
        return None
    def delta(k):
        return np.subtract(case[k],baseline[k])
    return dict(shiftMm=(delta('q')[:3]*1000).tolist(),
                anglesRad=delta('q')[3:].tolist(),wallN=delta('wallN').tolist(),
                pullsN=delta('pullsN').tolist())


def statics():
    rows = []
    moments = biases()
    for ref in read(flex.OUTPUT)['rows']:
        kg,dt = ref['kg'],ref['dt']
        require(ref['controlsOk'],'Original controls changed')
        for side in (881,725):
            f = frozen_for(kg,dt,side)
            cases = [equilibrium(f,k,v) for k,v in moments.items()]
            if side==881:
                baseline = cases
                for c,old in zip(cases[:3],ref['cases'],strict=True):
                    require(c['ok'] and c['momentKgMm']==old['momentKgMm'],'Lost control')
                    tensors.check(c['q'],old['q'])
            zero,pos,neg = cases[:3]
            if all(c['ok'] for c in cases):
                tensors.check(np.asarray(pos['q'])*tangent.REFLECT,neg['q'])
                tensors.check(zero['q'],cases[-1]['q'])
            for c,control in zip(cases,baseline,strict=True):
                c['changeFrom881'] = compare(c,control)
            rows.append(dict(kg=kg,dt=dt,cellsPerSide=side,shape=ref['shape'],
                             frozen=f,cases=cases))
    return rows



def frequencies(f,c,body,record,probe):
    require(c['momentKgMm']==record['momentKgMm'] and body['upperKg']==record['upperKg']
            and body['lowerKg']==record['lowerKg'],'Mismatch at mode root')
    tensors.check(body['lowerCentre'],-np.array(record['lowerLocalM']))
    tensors.check(record['upperLocalM'],np.asarray(body['upperCentre'])+
                  [c['momentKgMm']*.001/body['upperKg'],0.,0.])
    # Keep both body axis systems unchanged. Only the upper tensor varies.
    M = modes.mass(f,c,body,record['lowerKgM2'])
    angular = modes.kinematics(f,c,body)[3]
    def metric(upper):
        result = M+angular.T@(np.asarray(upper)-np.diag(body['upperInertia']))@angular
        tensors.check(result,result.T)
        require(min(np.linalg.eigvalsh(result))>0,'Indefinite kinetic form')
        return result
    def spectrum(metric,check):
        K = np.array(check['tangent'])
        values,_,error = modes.eigen(metric,.5*(K+K.T))
        return modes.frequencies(values),float(max(error))
    checks = probe['checks']
    primary = metric(record['upperKgM2'])
    hz,err = spectrum(primary,checks[-1])
    zero = metric(record['upperZeroYzKgM2'])
    require(probe['minimumSign']=='positive' and None not in hz,'Revisit static tangent')
    error = max(float(max(abs(np.subtract(hz,spectrum(primary,item)[0]))))
                for item in checks[:-1])
    return dict(hz=hz,zeroYzHz=spectrum(zero,checks[-1])[0],
                nativeUpperHz=spectrum(M,checks[-1])[0],maxResidual=err,
                maxStencilChangeHz=error,minimumCurvature=probe['finestMin'],
                maxSkewNorm=max(step['skewNorm'] for step in checks))


def add_modes(rows):
    records = read(UPPER)['rows']
    for row in rows:
        kg,dt,side = row['kg'],row['dt'],row['cellsPerSide']
        f = row['frozen']
        t = select(tensors.OUTPUT,kg,dt,side)
        trip = select(modes.MOTION,kg,dt)['trial']
        require(trip['rawHash']==f['rawHash'],'Wrong 12 s reference')
        body = dict(trip['body'],lowerCentre=-np.asarray(t['lowerLocalM']))
        legacy = select(modes.OUTPUT,kg,dt)['cases']
        probes = {}
        for i,c in enumerate(row['cases']):
            c['modes'] = None
            if not c['ok']:
                continue
            item, = [r for r in records if (r['kg'],r['dt'],r['cellsPerSide'],r['case'])
                     ==(kg,dt,side,c['case'])]
            tensors.check(item['lowerKgM2'],t['localKgM2'])
            m = c['momentKgMm']
            if m not in probes:
                probes[m] = tangent.probe(f,c)
            result = frequencies(f,c,body,item,probes[m])
            if side==881 and i<3:
                np.testing.assert_allclose(result['nativeUpperHz'],legacy[i]['localTensorHz'],
                                           atol=1.e-6,rtol=0)
            c['modes'] = result
        _,pos,neg = row['cases'][:3]
        if pos['ok'] and neg['ok']:
            np.testing.assert_allclose(pos['modes']['hz'],neg['modes']['hz'],atol=1.e-6,rtol=0)


def sources():
    paths = (UPPER,flex.OUTPUT,bounds.OUTPUT,tensors.OUTPUT,modes.MOTION,modes.OUTPUT,
             'scripts/nine_trim_hold_3d.py','scripts/nine_hold_modes.py',
             'scripts/nine_flex_hold.py','scripts/nine_flex_tangent.py',
             'simulation/scenarios/integration_i2_supported_transition_3d.json')
    return {p:sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}


def report():
    from scripts import nine_upper_tensor as upper
    pins = sources()
    for module in (flex,tensors,bounds,upper,modes):
        require(read(module.OUTPUT)['sources']==module.sources(),'Changed inputs '+module.OUTPUT)
    rows = statics()
    add_modes(rows)
    require(len(rows)==8 and pins==sources(),'Changed records')
    return dict(sources=pins,rows=rows,scope='Articulated static solutions at unchanged '
                '881-cell 12 s reference geometry and paid length. Hashes and original wall and '
                'line readings in frozen describe the source only. Symmetric frozen storage. '
                'Moments come from upper electronics only. Frequencies are sorted undamped '
                'local eigenvalues converted to Hz. No simulated 725-cell trajectory.',
                movingComparison=None,stability=None,physicalFit=None)


if __name__=='__main__':
    result = report()
    with (ROOT/OUTPUT).open('x',encoding='utf8',newline='\n') as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write('\n')
