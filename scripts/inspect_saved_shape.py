"""Geometric saved-frame diagnostic, not a convergence or stability proof."""
import argparse,json,hashlib,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from experiments import variational_winding as w


def geometry(points):
    p=np.asarray(points,dtype=float)
    if p.ndim!=2 or p.shape[1]!=3 or len(p)<2 or not np.all(np.isfinite(p)):raise ValueError('Finite polyline required')
    chord=p[-1]-p[0];length=float(np.linalg.norm(chord))
    if length<=0:raise ValueError('Nonzero endpoint chord required')
    relative=p-p[0];axial=relative@chord/length
    transverse=relative-np.outer(axial,chord/length)
    edges=np.linalg.norm(np.diff(p,axis=0),axis=1)
    return dict(chord_m=length,polyline_m=float(sum(edges)),max_transverse_m=float(max(np.linalg.norm(transverse,axis=1))),minimum_edge_m=float(min(edges)),maximum_edge_m=float(max(edges)))


def run(paths,targets=(.02,.05,.1,.2,.3,.4)):
    output=[];hashes={}
    for path in paths:
        report_path=path/('summary.json' if (path/'summary.json').exists() else 'failure.json')
        report=json.loads(report_path.read_text());frames_path=path/'frames.json';frames=json.loads(frames_path.read_text())
        model=report['model']['mechanical'];m=w.Model(**{k:tuple(v) if isinstance(v,list) else v for k,v in model.items()})
        times=np.array([f['time'] for f in frames]);rows=[]
        for target in targets:
            if target<times[0] or target>times[-1]:raise ValueError('Target outside retained frame interval')
            index=int(np.argmin(abs(times-target)));frame=frames[index];q=np.asarray(frame['q']);points=w.kinematics(m,q)[3]
            row=geometry(points);row.update(target_time=target,saved_time=frame['time'],payout_m=float(q[6]),payout_speed_m_s=float(frame['v'][6]));rows.append(row)
        output.append(dict(path=str(path),cells=m.cells,samples=rows))
        for file in (report_path,frames_path):hashes[str(file)]=hashlib.sha256(file.read_bytes()).hexdigest()
    return dict(scope=__doc__+' Nearest saved times are reported explicitly; no interpolation or between-frame extrema.',runs=output,inputs=hashes)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('paths',type=Path,nargs='+');p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output')
    result=run(a.paths);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
