"""Check exact held-motor/nonrotating-carrier decoupling against projection."""
from pathlib import Path
import hashlib,time
import numpy as np
from scripts import artifact_json
from work.n09_route_development import supported_initial as initial
a=initial.a


def main():
    out=Path('work/n09-held-decoupling-v1')
    if out.exists():raise ValueError('Fresh output required')
    out.mkdir();started=time.perf_counter();_,m,e,s,fixed,_=initial.fixture(16,open_frame=True);mm=m.mechanical
    q=np.array(s.drive.q);v=np.zeros(mm.size);system=a.d.ports.Sticking(mm,q,v,clutch=True,brake=True,fixed=fixed)
    active=system.active;M=system.mass(system.q);du=np.empty(len(active));eps=1e-25
    for k,i in enumerate(active):
        z=q.astype(complex);z[i]+=1j*eps;du[k]=a.w.potential(mm,z).imag/eps
    old=[];direct=[];reactions=[]
    for current in (-100.,0.,100.):
        force=e(q,v)[0];force[-2]+=current*m.electrical.gear.circuit.kt
        value,loads=system.response(system.q,system.v,force,'compiled');old.append(value);reactions.append(loads)
        direct.append(np.linalg.solve(M,force[active]-du))
    body=active!=mm.size-2
    result=dict(currents_A=[-100.,0.,100.],projected_nondrive_acceleration_change=float(np.max(abs(old[2][body]-old[0][body]))),
        direct_nondrive_acceleration_change=float(np.max(abs(direct[2][body]-direct[0][body]))),
        maximum_projected_direct_acceleration_difference=float(np.max(abs(np.array(old)-direct))),
        projected_initial_nondrive_acceleration=float(max(abs(old[1][body]))),direct_initial_nondrive_acceleration=float(max(abs(direct[1][body]))),
        direct_reduced_mass_motor_offdiagonal=float(max(abs(M[np.flatnonzero(active==mm.size-2)[0],body]))),
        reactions=reactions,wall_s=time.perf_counter()-started,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),physical_sources=a.source_manifest(),
        scope='Instantaneous v=0 algebraic decoupling test; direct force uses independent potential complex derivatives. No runtime path or physical parameters changed.')
    (out/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(result,flush=True)


if __name__=='__main__':main()
