"""Reuse the legacy eight-branch wrench solver on current rigid-body ports.

An ideal body-attached harness-node statics candidate, NOT routed skin contact
or an inventoried manufactured yoke. All designed rest lengths remain fixed.
"""
from pathlib import Path
from dataclasses import asdict
import argparse,copy,hashlib
import numpy as np
from scripts import n04_model as a,artifact_json
from simulation.src.odm_sim.stage09b1_routed_static_harness_3d import minimum_energy_nonnegative_wrench_solution
from work.n11_layout_candidates import candidate


def build(*,upper_front_eye_y=.8,upper_front_eye_z=.18,eye_halfspan=.32,package_widen=.12):
    c,exit=candidate(reverse=True,widen=package_widen,relocate=True,outboard=True,balance_body=True);m,env,s,report=a.build(c);mm=m.mechanical
    body=np.array(c['person']['center_assembly_m']);com=np.array(s.drive.q[mm.size-8:mm.size-5]);columns=[];branches=[];EA=100000.
    for sign in (-1,1):
        for name,eye_y,body_y,z in [('upper_front',.8,.2,.08),('upper_back',.7,.2,-.08),('lower_front',.2,-.35,.08),('lower_back',.1,-.35,-.08)]:
            eye=body+np.array([sign*eye_halfspan,upper_front_eye_y if name=='upper_front' else eye_y,upper_front_eye_z if name=='upper_front' else np.sign(z)*.18]);anchor=body+np.array([sign*.20,body_y,z]);delta=eye-anchor;length=np.linalg.norm(delta);u=delta/length
            columns.append(tuple(np.r_[u,np.cross(anchor-com,u)]));branches.append(dict(name=('left_' if sign<0 else 'right_')+name,eye=eye,anchor=anchor,length=length))
    target=(0.,mm.person_mass*9.81,0.,0.,0.,0.);solution=minimum_energy_nonnegative_wrench_solution(tuple(columns),tuple(EA/r['length'] for r in branches),target)
    c['straps']=[]
    for row,tension in zip(branches,solution['tensions_n']):
        rest=float(row['length']/(1+tension/EA))
        c['straps'].append(dict(chassis_assembly_m=row['eye'].tolist(),person_local_m=(row['anchor']-body).tolist(),rest_m=rest,stiffness_N_m=EA/rest,damping_N_s_m=100.))
        row.update(tension_N=tension,rest_m=rest,extension_m=row['length']-rest)
    c['provenance']['person']='Eight ideal body-fixed harness nodes; routing/contact/fit and a complete inventoried support structure remain unresolved'
    m,e,s,report=a.build(c);mm=m.mechanical;q=np.array(s.drive.q);v=np.zeros(mm.size);indices=np.arange(mm.size-8,mm.size-2)
    def force(q):return sum((spring.evaluate(mm,q,v)[0] for spring in e.base.springs),start=np.zeros(mm.size))
    f=force(q);residual=f[indices]+np.r_[mm.person_mass*np.array(mm.gravity),np.zeros(3)]
    J=np.zeros((6,6))
    for j,i in enumerate(indices):
        d=np.zeros(mm.size);d[i]=1e-6;J[:,j]=(force(q+d)[indices]-force(q-d)[indices])/(2e-6)
    minimum=float(min(np.linalg.eigvalsh(-.5*(J+J.T))));reciprocity=float(np.max(abs(J-J.T)))
    # Cartesian total internal force and moment, including body rotations.
    R,A=a.w.rotation(q[3:6]);B,C=a.w.rotation(q[mm.size-5:mm.size-2]);person_force=f[mm.size-8:mm.size-5]
    totalforce=f[:3]+person_force;totalmoment=np.cross(q[:3],f[:3])+np.linalg.solve(A.T,f[3:6])+np.cross(q[mm.size-8:mm.size-5],person_force)+np.linalg.solve(C.T,f[mm.size-5:mm.size-2])
    checks=dict(body_static_balance=max(abs(residual))<1e-7,force_action_reaction=max(abs(totalforce))<1e-8,moment_action_reaction=max(abs(totalmoment))<1e-8,
        reciprocal_elastic_tangent=reciprocity<1e-4,locally_restoring_with_carrier_fixed=minimum>0,positive_tensions=min(solution['tensions_n'])>0)
    return c,dict(branches=branches,force_solver=solution,person_residual=residual,total_internal_force_N=totalforce,total_internal_moment_Nm=totalmoment,
        fixed_carrier_body_tangent_minimum_eigenvalue=minimum,tangent_asymmetry=reciprocity,checks=checks,passed=all(checks.values()),
        full_free_equilibrium=False,structural_inventory_complete=False,body_contact_qualified=False,scope=__doc__)


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh mounting candidate required')
    c,result=build();args.output.mkdir();result.update(sources=a.source_manifest(),script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        helpers={name:hashlib.sha256(Path(name).read_bytes()).hexdigest() for name in ('work/n11_layout_candidates.py','work/n11_body_package_screen.py','scripts/n09_direct_package.py')})
    (args.output/'input.json').write_text(artifact_json.dumps(c),encoding='utf-8');(args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(result['checks'],flush=True)


if __name__=='__main__':main()
