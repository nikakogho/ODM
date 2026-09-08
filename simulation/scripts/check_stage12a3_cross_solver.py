"""Compare zero-payout ALE standing mode with the prior nodal RK4 solver."""
import hashlib
import json
import math
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import stage12a3_ale_cable as ale
from simulation.src.odm_sim import stage12a3_dynamic_cable as nodal


def main():
    paths=[Path(__file__),ROOT/'src/odm_sim/stage12a3_ale_cable.py',ROOT/'src/odm_sim/stage12a3_dynamic_cable.py',ROOT/'src/odm_sim/stage12a3_endpoint_ports.py',ROOT/'src/odm_sim/stage10a_flexible_cable_benchmarks.py']
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    sources={p.relative_to(ROOT).as_posix():sha(p) for p in paths}
    rows=[]; material=ale.Material(); duration=.1
    for n,old_n,old_dt in ((128,16,.0001),(256,32,.0001),(512,64,.00005)):
        stretches=tuple(1.02+.001*n*(math.sin(math.pi*(i+1)/n)-math.sin(math.pi*i/n)) for i in range(n))
        state=ale.State(0,1,stretches,(0.,)*n,0)
        steps=math.ceil(duration*material.c*n/.4); dt=duration/steps
        for _ in range(steps):
            state,_=ale.step(material,state,dt=dt,new_a=0,new_b=1,
                left_boundary=(state.stretches[0],-state.velocities[0]),
                right_boundary=(state.stretches[-1],-state.velocities[-1]))
        old=nodal.mode_case(old_n,old_dt)
        expected=[1.02*i/n+.001*math.sin(math.pi*i/n)*math.cos(math.pi*material.c*duration) for i in range(n+1)]
        positions=state.positions
        difference=max(abs(positions[i*n//old_n]-point[0]) for i,point in enumerate(old['final_positions_m'],1))
        rows.append({'ale_cells':n,'nodal_segments':old_n,'ale_dt':dt,'nodal_dt':old_dt,
            'maximum_solver_difference_m':difference,'ale_continuum_position_error_m':max(abs(a-b) for a,b in zip(positions,expected)),
            'end_position_residual_m':abs(positions[-1]-1.02)})
    gates={'finest_solver_difference_below_30_micrometres':rows[-1]['maximum_solver_difference_m']<3e-5,
           'differences_refine':all(b['maximum_solver_difference_m']<.7*a['maximum_solver_difference_m'] for a,b in zip(rows,rows[1:])),
           'continuum_errors_refine':all(b['ale_continuum_position_error_m']<.7*a['ale_continuum_position_error_m'] for a,b in zip(rows,rows[1:])),
           'fixed_end_geometry':all(r['end_position_residual_m']<1e-10 for r in rows),
           'sources_unchanged':all(sha(ROOT/p)==h for p,h in sources.items())}
    report={'gates':gates,'passed':all(gates.values()),'cases':rows,'sources':sources,
            'scope':'taut undamped fixed-end standing mode, no payout; not bitwise solver equivalence'}
    out=ROOT/'results/stage_12a3/ale'; out.mkdir(parents=True,exist_ok=True)
    (out/'cross-solver.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report)); return 0 if report['passed'] else 1


if __name__=='__main__': raise SystemExit(main())
