"""Local frozen-time spectrum with finite-difference step comparisons."""
import argparse,hashlib,json,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import receiver_local_dynamics as local,receiver_design_inputs as inputs
from scripts import carrier_person_backend as backend,receiver_tracking_policy as control
from scripts import supported_carrier_person as fixture,artifact_json,ale_port_checkpoint as checkpoint
from scripts import four_point_support as support
from dataclasses import replace

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--design',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--four-point',action='store_true');a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    model,_=inputs.parse(a.design.read_bytes());a.output.mkdir(parents=True)
    evaluate=inputs.receiver.evaluator(backend.evaluator());rows=[]
    files=[Path(__file__),Path(local.__file__),a.design,*[Path(m.__file__) for m in (support,inputs,inputs.person_inputs,inputs.receiver,backend,backend.inventory,backend.inventory.k,backend.person,backend.join,backend.join.legacy,backend.join.legacy.b,control,control.person,control.cached,control.cached.cache,control.person.drive_control,control.person.drive_control.tracking,fixture,fixture.initial_drive,local.core,local.core.static)]]
    hashes={**checkpoint.sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    for cells in (8,16):
        base,y,_,info=fixture.initial(cells)
        base=replace(base,drive=replace(base.drive,mechanical=replace(base.drive.mechanical,fixed_hook=None)))
        selected=replace(model.base,drive=replace(model.base.drive,mechanical=replace(model.base.drive.mechanical,cells=cells)))
        if base!=selected:raise ValueError('Diagnostic fixture must match input design')
        m=replace(model,base=base)
        if a.four_point:m=support.candidate(m)
        y=np.r_[y,0.];policy=control.build(m,y,info['required_output_torque_Nm'])
        rhs,origin=local.operator(m,y,evaluate,lambda t,z:control.command(policy,m,t,z)['duty'],0.)
        for step in (1e-5,1e-6,1e-7):
            matrix=local.jacobian(rhs,origin,step);eigen=np.linalg.eigvals(matrix)
            selected=sorted((z for z in eigen if z.imag>1. and abs(z.imag)<1000.),key=lambda z:z.real,reverse=True)
            row=dict(cells=cells,step=step,dimension=len(origin),rhs_norm=float(np.linalg.norm(rhs(np.zeros_like(origin)))),modes=[dict(real=float(z.real),frequency_Hz=float(z.imag/(2*np.pi))) for z in selected],all_eigenvalues=[[float(z.real),float(z.imag)] for z in eigen])
            rows.append(row);print(dict(cells=cells,step=step,modes=row['modes']),flush=True)
    result=dict(rows=rows,four_point=a.four_point,sources=hashes,sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in hashes.items()),scope='Frozen-time local tangent at initial support, including electrical states, fixed clutch and exact-state controller. Not a true stationary equilibrium (battery depletion), not global stability, not capacity/saturation/trajectory qualification. Neutral closure/rigid modes excluded from displayed oscillatory list only.')
    (a.output/'summary.json').write_text(artifact_json.dumps(result))
