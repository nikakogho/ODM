"""Reproduce the installed BDF first-step scratch-buffer warning, without edits."""
import hashlib,json,warnings
from pathlib import Path
import numpy as np
import scipy
from scipy.integrate import BDF
import scipy.integrate._ivp.bdf as module


def solve(poison):
    s=BDF(lambda t,y:-y,0.,np.array([1.]),.1,rtol=1e-8,atol=1e-10,max_step=.01)
    # D[2:] is np.empty storage in the installed implementation. A signalling
    # NaN makes its first unused-difference subtraction deterministic.
    if poison:s.D[2:]=np.array([0x7ff0000000000001],dtype=np.uint64).view(np.float64)[0]
    else:s.D[2:]=0.
    states=[]
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        while s.status=='running':s.step();states.append([s.t,float(s.y[0])])
    return states,[dict(message=str(w.message),filename=w.filename,line=w.lineno) for w in caught]


if __name__=='__main__':
    clean,cw=solve(False);poisoned,pw=solve(True)
    delta=float(np.max(abs(np.array(clean)-np.array(poisoned))))
    r=dict(passed=delta==0. and bool(pw) and not cw,accepted_state_difference=delta,clean_warnings=cw,poisoned_warnings=pw,
        scipy=scipy.__version__,implementation_sha256=hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest(),
        probe_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        scope='Installed BDF scratch-buffer reproduction; no physics change, no proof about arbitrary warnings')
    out=Path('work/n09-bdf-scratch-v1')
    if out.exists():raise ValueError('Fresh output required')
    out.mkdir(parents=True);(out/'summary.json').write_text(json.dumps(r,indent=2),encoding='utf-8');print(r)
