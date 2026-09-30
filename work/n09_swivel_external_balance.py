"""External wrench required by the actual supported swivel equilibrium."""
from dataclasses import replace
from pathlib import Path
import argparse,hashlib
import numpy as np
from scripts import n09_support_balance as balance,n09_swivel_body as swivel,artifact_json
from work import n09_swivel_loaded_probe as loader


def main():
    p=argparse.ArgumentParser();p.add_argument('--initial',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh wrench audit required')
    c,m,e,s,fixed=loader.load(args.initial);mm=m.mechanical;q=np.array(s.drive.q);a=loader.a
    mass=mm.dry_mass+mm.person_mass+mm.hook_mass+mm.density*mm.total_length
    base=a.w.potential(replace(mm,gravity=(0.,0.,0.)),q)
    moment=np.array([base-a.w.potential(replace(mm,gravity=tuple(np.eye(3)[i])),q) for i in range(3)])
    center=moment/mass;hook=7+3*(mm.cells-1);force=e.base.springs[-1].evaluate(mm,q,np.zeros(mm.size))[0][hook:hook+3]
    # Independent direct material quadrature, not another gravity derivative.
    R,_=a.w.rotation(q[3:6]);points=a.w.kinematics(mm,q)[3];h=np.diff(a.w.reference_knots(mm,q[6]))
    direct=mm.dry_mass*q[:3]+mm.person_mass*q[mm.size-8:mm.size-5]+mm.hook_mass*points[-1]
    direct+=mm.density*np.sum(h[:,None]*(points[:-1]+points[1:])/2,axis=0)
    direct+=mm.carriage_mass*(R@np.array(mm.carriage_slope))*(q[6]-mm.carriage_reference_length)
    Q,_=swivel.frame(mm,q);direct+=mm.swivel_mass*R@(Q-np.eye(3))@(np.array(mm.swivel_center)-mm.swivel_pivot)
    wound=mm.total_length-q[6];sigma=(np.arange(32768)+.5)*wound/32768;k=mm.winding_pitch/(2*np.pi);rh=np.hypot(mm.core_radius,k)
    theta=(sigma-wound)/rh;helix=np.column_stack((mm.core_radius*np.cos(theta),mm.core_radius*np.sin(theta),mm.winding_start_axial+k/rh*sigma))
    axis=np.array(mm.axis);radial=np.array(mm.winding_radial);B=R@np.column_stack((radial,np.cross(axis,radial),axis))
    direct+=mm.density*wound*(q[:3]+R@np.array(mm.drum_center)+B@np.mean(helix,axis=0))
    difference=float(np.linalg.norm(direct/mass-center))
    if difference>1e-7:raise ValueError('Independent COM quadrature mismatch')
    result=balance.external_balance(center,mass,mm.gravity,q[hook:hook+3],force)
    result.update(scope=__doc__,total_mass_kg=mass,center_of_mass_m=center,receiver_attachment_m=q[hook:hook+3],receiver_force_N=force,
        required_support_moment_Nm=float(np.linalg.norm(result['required_static_support_moment_about_com_Nm'])),independent_COM_error_m=difference,independent_COM_gate_m=1e-7,
        exact_source_contract_checked=True,input_sha256=hashlib.sha256(args.initial.read_bytes()).hexdigest(),driver_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        freely_suspended_pose_qualified=False,interpretation='Explicit fixture supports supply this missing external wrench. Internal swivel/harness forces cannot remove total-system external torque. This is not eventual free-body attitude or a dynamic fall prediction.')
    args.output.mkdir();(args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(artifact_json.dumps(result))


if __name__=='__main__':main()
