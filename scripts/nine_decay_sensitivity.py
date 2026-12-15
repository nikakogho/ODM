"""Single-worker nonlinear hold at three joint damping scales."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from types import FunctionType, ModuleType

from numba import njit
from scripts import nine_hold_decay as baseline

ROOT,read,require = baseline.ROOT,baseline.read,baseline.require
OUTPUT = 'project/nine-decay-sensitivity.json'


def sources():
    pins = baseline.sources()
    require(pins==read(baseline.OUTPUT)['sources'],'Changed release')
    for k in (baseline.OUTPUT,'scripts/nine_decay_sensitivity.py'):
        pins[k] = sha256((ROOT/k).read_bytes()).hexdigest()
    return pins


def changed(fun,**values):
    """Bind fresh globals only on the cloned call graph, never on the control."""
    return FunctionType(fun.__code__,dict(fun.__globals__,**values),fun.__name__,
                        fun.__defaults__,fun.__closure__)


def response(scale):
    # Numba treats the base damping tuple as a compile-time constant.
    # Only change C. The soft-limit damping stays unchanged.
    law = baseline.laws
    damping = tuple(scale*c for c in law.C)
    joint = njit(changed(law.joint.py_func,C=damping))
    clone = ModuleType('scaled_joint')
    clone.joint = joint
    rhs = njit(changed(baseline.rhs.py_func,laws=clone))
    integrate = njit(changed(baseline.integrate.py_func,rhs=rhs))
    return changed(baseline.run,rhs=rhs,integrate=integrate)


def report():
    pins = sources()
    release = read(baseline.flex.OUTPUT)
    original = read(baseline.OUTPUT)
    rows = []
    for scale in (0.,.5,1.):
        run = response(scale)
        for row,control in zip(release['rows'],original['rows'],strict=True):
            cases = []
            for case,ref in zip(row['cases'],control['cases'],strict=True):
                result = run((row,case))
                require(result['momentKgMm']==ref['momentKgMm'] and
                        result['disturbanceJ']==ref['disturbanceJ'],'Different kick')
                if scale==1.:
                    require(result==ref,'Lost nominal control')
                if scale==0.:
                    require(result['lossJ'][2]==0.,'Joint dissipation survived')
                result.pop('trace')
                cases.append(result)
            rows.append(dict(scale=scale,cases=cases,**{k:v for k,v in control.items() if k!='cases'}))
    require(len(rows)==12 and sources()==pins,'Missing rows or source change')
    return dict(sources=pins,rows=rows,durationS=baseline.DURATION,lossOrder=original['lossOrder'],
                nominal=list(baseline.laws.C),physicalFit=None,fullReturn=None,stability=None,
                scope='Fixed-payout virtual hold. Only the three joint rate coefficients vary. '
                      'Unchanged wall, line, soft-limit and drag laws. No human calibration.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,allow_nan=False,indent=2)
        stream.write('\n')
