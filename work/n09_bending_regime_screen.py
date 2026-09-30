"""Local missing-bending sensitivity on saved physical states, not dynamics.

EI values are deliberate sensitivity coordinates, NOT measured bounds or a
selected material law. Axial EA cannot determine braided-rope bending rigidity.
The original zero-EI failures remain. No damping or stiffness is tuned to pass.
"""
from pathlib import Path
import argparse,hashlib,json
from dataclasses import replace
import numpy as np
from scripts import cable_bending as bending,artifact_json
from experiments import variational_winding as w,variational_ports as ports
from work import n09_branch_matrix_probe as loader


def screen(m,s,fixed):
    mm=m.mechanical;q=np.asarray(s.drive.q);v=np.asarray(s.drive.v);points,maps=w.kinematics(mm,q)[3:];strains=[];tensions=[];rates=[]
    for i in range(mm.cells):
        edge=points[i+1]-points[i];L=np.linalg.norm(edge);h=w.reference_element(mm,q[6],i)[0]
        strains.append(L/h-1);rates.append((edge/L)@((maps[i+1]-maps[i])@v)/h);tensions.append(mm.ea*max(0.,strains[-1]))
    system=ports.Sticking(mm,q,v,brake=True,clutch=False,fixed=fixed);active=system.active;M=w.mass(mm,q)[np.ix_(active,active)]
    F,U=bending.evaluate(mm,q,bending.Parameters(1.));rows=[];hook=7+3*(mm.cells-1)
    for EI in (0.,1e-8,1e-6,1e-4,1e-2):
        force=EI*F;acc=np.linalg.solve(M,force[active]);nodal=force[7:7+3*mm.cells].reshape(-1,3)
        rows.append(dict(EI_N_m2=EI,bending_energy_J=EI*U,maximum_node_force_N=float(max(np.linalg.norm(nodal,axis=1))),
            hook_direct_force_N=float(np.linalg.norm(force[hook:hook+3])),maximum_active_acceleration_change=float(max(abs(acc))),
            person_vertical_acceleration_change_m_s2=float(acc[list(active).index(mm.size-7)]),carrier_vertical_acceleration_change_m_s2=float(acc[list(active).index(1)])))
    return dict(time_s=s.drive.time,axial_strain=strains,axial_elastic_tensions_N=tensions,strain_rates_s_inv=rates,sensitivity=rows,
                bending_rigidity_measured=False,full_trajectory_comparison=False)


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh bending regime screen required')
    path=Path('work/n09-slack-prestall-state-v1/summary.json');old,m,e,s,fixed=loader.load(path)
    baseline=json.loads(Path('work/n09-supported-slack-v1-free8/summary.json').read_text())
    equilibrium=loader.cp.a.restart.restore(loader.cp.legacy.native_template(s),baseline['equilibrium_state'])
    result=dict(scope=__doc__,states=dict(equilibrium=screen(m,equilibrium,fixed),near_stall=screen(m,s,fixed)),
        input_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),equilibrium_source_sha256=hashlib.sha256(Path('work/n09-supported-slack-v1-free8/summary.json').read_bytes()).hexdigest(),
        sources={str(Path(x.__file__).name):hashlib.sha256(Path(x.__file__).read_bytes()).hexdigest() for x in (bending,w,ports)},script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    args.output.mkdir();(args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(result['states']['near_stall']['sensitivity'],flush=True)


if __name__=='__main__':main()
