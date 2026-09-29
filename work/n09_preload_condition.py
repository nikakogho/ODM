"""Diagnose the held preloading Jacobian at a retained accepted state."""
from dataclasses import replace
from pathlib import Path
import json,hashlib,time
import numpy as np
from scipy.linalg import eigvals
from scripts import n09_held_tangent as tangent,n09_driven_held_block as block,n05_mission as mission,artifact_json
from work.n09_route_development import supported_initial as initial
a=initial.a


def main():
    out=Path('work/n09-preload-conditioning-v1')
    if out.exists():raise ValueError('Fresh output required')
    out.mkdir();began=time.perf_counter();path=Path('work/n09-routed-retrieve-probe-v1/summary.json');saved=json.loads(path.read_text())
    c,m,e,s,fixed,_=initial.fixture(16,open_frame=True)
    if artifact_json.normalize(__import__('dataclasses').asdict(m))!=saved['model']:raise ValueError('Physical model mismatch')
    raw=saved['final_state']['drive'];values={k:tuple(v) if k in ('q','v','circuit') else v for k,v in raw.items()}
    d=replace(s.drive,**values);command=mission.controller(m,saved['control'],'nominal')
    origin,rhs,finish=a.d.interval(m,d,environment=e,fixed=fixed,isolated=False,_event_probe=True)
    rates=lambda t,z:rhs.electrical_rates(origin+z,request_override=command(finish(origin+z,t,check=False)))
    p=tangent.Prepared(m,e,d,fixed);J=block.evaluate(m,e,d,fixed,p,0.,np.zeros_like(origin),origin,rates)
    n=rhs.coordinate_count;f=rhs(origin,request_override=command(d));M=np.linalg.inv(p.inverse)
    eigen=eigvals(J[:2*n+3,:2*n+3]);rows=[]
    scale=np.ones(len(origin));scale[:n]=np.sqrt(np.diag(M));scale[n:2*n]=scale[:n]
    for dt in (1e-6,1e-4,.001,.01):
        B=np.eye(len(origin))-dt*J
        rows.append(dict(coefficient_s=dt,condition_unscaled=float(np.linalg.cond(B)),condition_mass_diagonal_scaled=float(np.linalg.cond(scale[:,None]*B/scale[None,:]))))
    result=dict(source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        state_time_s=d.time,conditions=rows,max_real_eigenvalue_s_inverse=float(max(eigen.real)),min_real_eigenvalue_s_inverse=float(min(eigen.real)),
        max_abs_imaginary_eigenvalue_s_inverse=float(max(abs(eigen.imag))),max_physical_acceleration=float(max(abs(f[n:2*n]))),
        max_cable_speed_m_s=max(abs(np.array(d.v)[7:7+3*m.mechanical.cells])),guide_speed_rad_s=d.v[m.mechanical.guide_index],
        wall_s=time.perf_counter()-began,scope='Local conditioning/stability diagnostic only; scaling not installed, no trajectory pass')
    (out/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(result,flush=True)


if __name__=='__main__':main()
