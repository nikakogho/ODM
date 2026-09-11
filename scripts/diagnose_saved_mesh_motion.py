"""Interpolated saved-frame diagnostic; not an all-time or convergence gate."""
import argparse,json,hashlib
from pathlib import Path
import numpy as np


def run(paths):
    frames=[json.loads((path/'frames.json').read_text()) for path in paths]
    reports=[json.loads((path/('summary.json' if (path/'summary.json').exists() else 'failure.json')).read_text()) for path in paths]
    output=[]
    for target in (.02,.05,.1,.2,.3,.4):
        states=[]
        for fs,report in zip(frames,reports):
            times=np.array([f['time'] for f in fs]);j=int(np.searchsorted(times,target))
            if j==0 or j==len(fs):raise ValueError('Diagnostic target outside saved frames')
            a,b=fs[j-1:j+1];z=(target-a['time'])/(b['time']-a['time']);q=(1-z)*np.array(a['q'])+z*np.array(b['q']);cells=report['model']['mechanical']['cells'];states.append((q,q[7+3*(cells-1):7+3*cells]))
        output.append(dict(time=target,hook_difference=float(np.linalg.norm(states[0][1]-states[1][1])),payouts=[float(s[0][6]) for s in states]))
    return dict(scope=__doc__,samples=output,inputs={str(path/'frames.json'):hashlib.sha256((path/'frames.json').read_bytes()).hexdigest() for path in paths})


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('paths',type=Path,nargs=2);a=p.parse_args();print(json.dumps(run(a.paths),indent=2))
