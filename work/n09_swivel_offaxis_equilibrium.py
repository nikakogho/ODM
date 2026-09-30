"""Does free yaw retain a loaded guided static route at off-axis receivers?

Fresh static solves with explicit carrier/person transverse/attitude supports.
Rotating a seed is not a physical manoeuvre. Brake insufficiency, force-balance
failure and loss of guide contact are separate outcomes and are all retained.
"""
from pathlib import Path
from dataclasses import replace,asdict
import argparse,hashlib,time
import numpy as np
from scipy.spatial.transform import Rotation
from scripts import artifact_json,n09_swivel_body as swivel,n09_rolling_guide as guide
from scripts.variational_dissipation import quadrature_rule
from work import n09_swivel_loaded_probe as loader,n09_offaxis_audit as audit
a=loader.a


def patches(mm,e,q):
    R,_=a.w.rotation(q[3:6]);axis=R@swivel.spin_axis(mm,q);local,_=swivel.local_point(mm,q,e.guide.center);center=q[:3]+R@local
    points=a.w.kinematics(mm,q)[3];nodes,weights=quadrature_rule(e.order);loads=np.zeros(9);counts=np.zeros(9,dtype=int)
    for i in range(mm.cells):
        h=a.w.reference_element(mm,q[6],i)[0]
        for node,weight in zip(nodes,weights):
            z=(node+1)/2;delta=(1-z)*points[i]+z*points[i+1]-center;depth,normal,patch=audit.contact_patch(delta,axis,e.guide,mm.diameter/2)
            if depth>0:counts[patch]+=1;loads[patch]+=e.guide.stiffness*depth*h*weight/2
    return dict(counts=counts,normal_loads_N=loads,has_guide_contact=bool(sum(counts)),groove_only=bool(counts[0] and not any(counts[1:])))


def main():
    p=argparse.ArgumentParser();p.add_argument('--initial',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh off-axis screen required')
    before=loader.initial.sources();c,m,e,s,fixed=loader.load(args.initial);mm=m.mechanical;q0=np.array(s.drive.q);R,_=a.w.rotation(q0[3:6]);axis=R@np.array(mm.swivel_axis)
    E=q0[:3]+R@np.array(mm.swivel_pivot);anchor=np.array(e.base.springs[-1].a.position);began=time.perf_counter();rows=[];args.output.mkdir()
    protocol=dict(scope=__doc__,angles_deg=[0,15,-15,30,-30,45,-45,60,-60],sources=before,input_sha256=hashlib.sha256(args.initial.read_bytes()).hexdigest(),
        driver_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),contact_audit_sha256=hashlib.sha256(Path(audit.__file__).read_bytes()).hexdigest(),
        force_gate_N=.001,acceleration_gate=1e-4,brake_limit_Nm=145.,physical_manoeuvre=False)
    (args.output/'protocol.json').write_text(artifact_json.dumps(protocol),encoding='utf-8')
    for angle in protocol['angles_deg']:
        q=q0.copy();Q=Rotation.from_rotvec(np.radians(angle)*axis).as_matrix();q[mm.swivel_index]+=np.radians(angle)
        points=q[7:7+3*mm.cells].reshape((-1,3));q[7:7+3*mm.cells]=(E+(points-E)@Q.T).ravel()
        moved=replace(e.base.springs[-1],a=replace(e.base.springs[-1].a,position=tuple(E+Q@(anchor-E))));env=replace(e,base=replace(e.base,springs=(*e.base.springs[:-1],moved)))
        start=replace(s,drive=replace(s.drive,q=tuple(q)));row=dict(receiver_rotation_deg=angle)
        try:
            state,balance=loader.initial.solve(m,env,start,fixed);q=np.array(state.drive.q)
            row.update(balance=balance,q=q,receiver_anchor_m=moved.a.position,contact=patches(mm,env,q),
                static_balance_pass=bool(balance['force_residual_N']<=.001 and balance['acceleration_max']<=1e-4 and balance['weight_error_N']<=.002),
                brake_holds=abs(balance['brake_reaction_Nm'])<=145.)
            row['guided_hold_pass']=bool(row['static_balance_pass'] and row['brake_holds'] and row['contact']['has_guide_contact'])
        except Exception as error:row.update(failure=repr(error),guided_hold_pass=False)
        rows.append(row);(args.output/(str(angle)+'.json')).write_text(artifact_json.dumps(row),encoding='utf-8')
        print(artifact_json.dumps({k:v for k,v in row.items() if k not in ('q','balance')}),flush=True)
    result=dict(protocol=protocol,rows=rows,sources_unchanged=before==loader.initial.sources(),wall_s=time.perf_counter()-began,retention_dynamics_qualified=False)
    (args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')


if __name__=='__main__':main()
