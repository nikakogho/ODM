"""Early N11 dependency audit of the existing two-point carrier mounting.

No design change or physical-use claim. A rotation about the line through two
strap attachment points leaves both endpoints fixed, so those strap forces
cannot balance a nonzero external torque about that line in the upright pose.
"""
from pathlib import Path
from dataclasses import asdict,replace
import argparse,json,hashlib
import numpy as np
from scripts import n04_model as a,n09_routed_checkpoint as legacy,artifact_json


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh evidence required')
    args.output.mkdir();path=Path('work/n09-direct-initial16-v4/summary.json');raw=json.loads(path.read_text());sources=a.source_manifest()
    if not raw['completed'] or not raw['sources_unchanged'] or any(raw['sources'].get(k)!=v for k,v in sources.items()):raise ValueError('Source-identical physical fixture required')
    m,e,template,report=a.build(raw['input']);mm=m.mechanical
    if artifact_json.normalize(asdict(m))!=raw['model']:raise ValueError('Exact physical model')
    receiver=a.e.Spring(a.e.Point('world',(0.,0.,0.)),a.e.Point('hook'),0.,100000.,100.)
    e=a.restart.restore(legacy.native_template(replace(e,base=replace(e.base,springs=(*e.base.springs,receiver)))),raw['environment'])
    s=a.restart.restore(legacy.native_template(replace(template,modes=(0,0))),raw['state']);q=np.asarray(s.drive.q);v=np.asarray(s.drive.v)
    if np.any(v!=0) or len(e.base.springs)!=3:raise ValueError('Exactly two straps and static retained state required')
    mounts=[a.e.point(mm,q,spring.a)[0] for spring in e.base.springs[:-1]];mid=(mounts[0]+mounts[1])/2;axis=mounts[1]-mounts[0];axis/=np.linalg.norm(axis)
    R,J=a.w.rotation(q[3:6]);pivot=np.zeros(mm.size);pivot[:3]=np.cross(axis,q[:3]-mid);pivot[3:6]=np.linalg.solve(J,axis)
    # Independent virtual-work and finite-rotation identities for the claimed
    # missing mounting moment, not a rank heuristic for stability.
    point_speeds=[a.e.point(mm,q,spring.a)[1]@pivot for spring in e.base.springs[:-1]]
    strap_work=[float(spring.evaluate(mm,q,v)[0]@pivot) for spring in e.base.springs[:-1]]
    test_R=a.w.rotation(.27*axis)[0]
    moved=[mid+test_R@(point-mid) for point in mounts]
    assert max(np.linalg.norm(x) for x in point_speeds)<1e-12
    assert max(abs(x) for x in strap_work)<1e-9
    assert max(np.linalg.norm(x-y) for x,y in zip(moved,mounts))<1e-12
    # At rest the canonical net force is external generalized force minus the
    # potential gradient. Only six carrier components are needed; evaluate
    # them by the independent complex-step potential formula directly.
    f=e(q,v)[0];du=np.zeros(mm.size)
    for i in range(6):
        z=np.asarray(q,dtype=complex);z[i]+=1e-25j;du[i]=a.w.potential(mm,z).imag/1e-25
    net=f-du;torque=float(net@pivot)
    tau=np.linalg.solve(J.T,net[3:6]);wrench=float(axis@(tau+np.cross(q[:3]-mid,net[:3])))
    assert abs(torque-wrench)<1e-9
    result=dict(sources=sources,sources_unchanged=sources==a.source_manifest(),input_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        instrumentation_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),mounts_world_m=mounts,pivot_axis=axis,pivot_midpoint_m=mid,
        point_velocity_under_unit_pivot=point_speeds,strap_virtual_power_under_unit_pivot_W=strap_work,net_pivot_torque_Nm=torque,
        independently_transformed_wrench_Nm=wrench,upright_two_strap_equilibrium_possible=abs(torque)<1e-6,
        scope=__doc__,not_established='Final hanging pose, dynamic stability, body contact pressure, required hardware ratings or safety.')
    (args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print({k:v for k,v in result.items() if k!='sources'},flush=True)


if __name__=='__main__':main()
