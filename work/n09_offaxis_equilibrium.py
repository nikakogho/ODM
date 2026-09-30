"""Bounded static off-axis guide-load path, not dynamic rope retention.

Start from the retained supported equilibrium. Rotate only the outgoing
span/receiver about its nominal exit, keeping material, hardware, real strap
rest lengths and body supports. Find a full 3D equilibrium, without imposing
rope/guide contact. An unresolved solve is not evidence of physical escape.
"""
from dataclasses import asdict,replace
from pathlib import Path
import argparse,hashlib,json,time
import numpy as np
from scipy.spatial.transform import Rotation
from experiments import variational_compiled as compiled
from scripts import artifact_json,n09_held_tangent as tangent,n09_rolling_guide as rolling
from work import n09_branch_matrix_probe as loader


def main():
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--angles',type=float,nargs='+',default=[0.,5.,10.,20.,-5.,-10.,-20.]);p.add_argument('--incremental',action='store_true');args=p.parse_args()
    if not args.angles or any(not np.isfinite(x) or abs(x)>60 for x in args.angles):raise ValueError('Bounded finite off-axis angles required')
    if args.output.exists():raise ValueError('Fresh off-axis screen required')
    old,m,e,template,fixed=loader.load(args.input);a=loader.cp.a;mm=m.mechanical;began=time.perf_counter();args.output.mkdir()
    if any(old['sources'].get(k)!=v for k,v in a.source_manifest().items()):raise ValueError('Unchanged physical source required')
    s=a.restart.restore(loader.cp.legacy.native_template(replace(template,modes=(0,0))),old['equilibrium_state'])
    s=replace(s,drive=replace(s.drive,mode='both',isolated=True),modes=(0,0));q0=np.array(s.drive.q);v=np.zeros(mm.size)
    if np.max(np.abs(s.drive.v))!=0:raise ValueError('True zero-velocity equilibrium required')
    fractions=np.asarray(mm.mesh_fractions);positive=np.flatnonzero(fractions>0)
    if not len(positive) or positive[0]<2:raise ValueError('Explicit fixed inlet/contact window and affine free span required')
    free_begin=int(positive[0]-1)
    points=a.w.kinematics(mm,q0)[3];exit=points[free_begin];R,_=a.w.rotation(q0[3:6]);axis=R@np.array(mm.guide_axis)
    vertical=np.array([0.,1.,0.]);rotation_axis=np.cross(vertical,axis);rotation_axis/=np.linalg.norm(rotation_axis)
    anchor=np.array(e.base.springs[-1].a.position);positions=np.r_[1,np.arange(7,7+3*mm.cells),mm.size-7]
    params=compiled.parameters(mm);before=a.source_manifest();rows=[];failure=None
    protocol=dict(scope=__doc__,angles_deg=args.angles,incremental_static_initialization=args.incremental,free_begin_index=free_begin,budget_s=300.,force_gate_N=.001,acceleration_gate_m_s2=1e-4,
        maximum_newton_iterations=30,sources=before,input_sha256=hashlib.sha256(args.input.read_bytes()).hexdigest(),
        script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (args.output/'protocol.json').write_text(artifact_json.dumps(protocol),encoding='utf-8')
    def check_budget():
        if time.perf_counter()-began>300:raise RuntimeError('Off-axis static investigation review budget')
    def force(q,env):
        check_budget();f=env(q,v)[0];acc,M=compiled.evaluate_raw(params,q,v,f);return (M@acc)[positions],M
    try:
        seed=q0.copy();seed_angle=0.
        for degrees in protocol['angles_deg']:
            if degrees==0:seed=q0.copy();seed_angle=0.
            if args.incremental and abs(degrees-seed_angle)>5.000001:raise ValueError('Incremental static step exceeds five degrees or lacks converged predecessor')
            U=Rotation.from_rotvec(np.radians(degrees)*rotation_axis).as_matrix();q=seed.copy() if args.incremental else q0.copy()
            step=Rotation.from_rotvec(np.radians(degrees-seed_angle)*rotation_axis).as_matrix() if args.incremental else U
            for i in range(free_begin,mm.cells):q[7+3*i:10+3*i]=exit+step@(q[7+3*i:10+3*i]-exit)
            world=replace(e.base.springs[-1].a,position=tuple(exit+U@(anchor-exit)))
            spring=replace(e.base.springs[-1],a=world);env=replace(e,base=replace(e.base,springs=(*e.base.springs[:-1],spring)))
            history=[];reason=None
            for iteration in range(30):
                f,M=force(q,env);residual=float(max(abs(f)));history.append(residual)
                drive=replace(s.drive,q=tuple(q));y,rhs,_=a.d.interval(m,replace(drive,mode='brake'),environment=env,fixed=fixed,isolated=True,clutch_capacity=0.,brake_capacity=145.,_event_probe=True)
                acceleration=float(max(abs(rhs(y)[rhs.coordinate_count:2*rhs.coordinate_count])))
                if residual<=.001 and acceleration<=1e-4:break
                active,K,_=tangent.mechanical_blocks(m,env,drive,fixed,guide_derivative='local')
                ix=[list(active).index(i) for i in positions];D=(M[np.ix_(active,active)]@K)[np.ix_(ix,ix)]
                delta=np.linalg.solve(D,-f);accepted=False
                for power in range(12):
                    trial=q.copy();trial[positions]+=delta*2.**(-power)
                    value,_=force(trial,env)
                    if np.linalg.norm(value)<np.linalg.norm(f):q=trial;accepted=True;break
                if not accepted:reason='Static Newton line search unresolved';break
            else:reason='Static Newton iteration budget'
            f,_=force(q,env);guide=rolling.evaluate(mm,q,v,env.guide,env.order)[3]
            row=dict(angle_deg=degrees,seed_angle_deg=seed_angle if args.incremental else 0.,converged=reason is None,reason=reason,force_residual_N=float(max(abs(f))),
                acceleration_m_s2=acceleration,history=history,q=q,receiver_anchor_m=world.position,guide=guide,
                brake_reaction_Nm=rhs.last_reactions.get('brake'),within_brake_capacity=abs(rhs.last_reactions.get('brake',float('inf')))<=145.,
                dynamic_retention_qualified=False)
            rows.append(row);(args.output/'states.json').write_text(artifact_json.dumps(rows),encoding='utf-8')
            print({k:row[k] for k in ('angle_deg','converged','reason','force_residual_N','acceleration_m_s2')},flush=True)
            if args.incremental and reason is None:seed=q.copy();seed_angle=degrees
            elif args.incremental:break
    except Exception as exc:failure=repr(exc)
    result=dict(protocol=protocol,rows=rows,failure=failure,completed=failure is None and len(rows)==len(protocol['angles_deg']),
        all_requested_states_converged=failure is None and len(rows)==len(protocol['angles_deg']) and all(r['converged'] for r in rows),wall_s=time.perf_counter()-began,
        sources_unchanged=before==a.source_manifest(),static_screen_only=True,physical_retention_qualified=False)
    (args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(dict(failure=failure,wall_s=result['wall_s']),flush=True)


if __name__=='__main__':main()
