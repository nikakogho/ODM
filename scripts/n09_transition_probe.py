"""Read-only active-branch diagnostic at a retained transport failure state.

Counts whether finite derivative perturbations cross constitutive branches.
It is not a trajectory, derivative-error bound or a change to a material law.
"""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
from scripts import n09_transport as transport


def inspect(path):
    r=json.loads(path.read_text())
    if r['sources']!=transport.sources():raise ValueError('Exact retained transport source required')
    _,m,env,_,fixed,_=transport.fixture(r['kind'],r['cells'],r['backend'],r['constitutive']['strain_viscosity_N_s'])
    mm=m.mechanical;q=np.array(r['last_accepted']['q']);v=np.array(r['last_accepted']['v']);eta=env.dissipation.strain_viscosity
    def branches(q):
        points,maps=transport.a.w.kinematics(mm,q)[3:];h=q[6]/mm.cells
        edge=np.diff(points,axis=0);length=np.linalg.norm(edge,axis=1);strain=length/h-1
        rates=np.einsum('ij,ijk,k->i',edge/length[:,None],np.diff(maps,axis=0),v)/h-(strain+1)/q[6]*v[6]
        total=mm.ea*strain+eta*rates
        return np.column_stack((strain>0,(strain>0)&(total>0))),strain,rates,total
    base,strain,rates,total=branches(q);active=[i for i in range(mm.size) if i not in fixed];rows=[]
    for relative in (1e-6,1e-7,1e-8):
        changed=[]
        for i in active:
            h=relative*max(1.,abs(q[i]));delta=np.eye(mm.size)[i]*h
            minus=branches(q-delta)[0];plus=branches(q+delta)[0]
            cells=np.flatnonzero(np.any(minus!=plus,axis=1)|np.any(minus!=base,axis=1)|np.any(plus!=base,axis=1))
            if len(cells):changed.append(dict(coordinate=i,step=h,elements=cells.tolist()))
        rows.append(dict(relative_step=relative,probed_position_columns=len(active),branch_crossing_columns=len(changed),changes=changed))
    return dict(input_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),sources=r['sources'],
        diagnostic_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),time_s=r['last_accepted']['time_s'],
        strain=strain.tolist(),strain_rate_s_inverse=rates.tolist(),unclipped_load_N=total.tolist(),active_branches=base.tolist(),probes=rows,
        scope='Local branch-crossing diagnostic, not physical model or trajectory qualification')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh output required')
    r=inspect(args.input);args.output.mkdir(parents=True);(args.output/'summary.json').write_text(json.dumps(r,indent=2,allow_nan=False))
    print(dict(time_s=r['time_s'],probes=[{k:v for k,v in row.items() if k!='changes'} for row in r['probes']]))
