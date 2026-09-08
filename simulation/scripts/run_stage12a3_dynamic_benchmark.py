"""Save dynamic cable benchmarks; report failed qualification, never hide it."""
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import stage12a3_dynamic_cable as m


def main():
    out=ROOT/'results/stage_12a3/dynamic_benchmark'; out.mkdir(parents=True,exist_ok=True)
    files=[Path(__file__),ROOT/'src/odm_sim/stage12a3_dynamic_cable.py',ROOT/'src/odm_sim/stage12a3_endpoint_ports.py',ROOT/'src/odm_sim/stage10a_flexible_cable_benchmarks.py',ROOT/'src/odm_sim/stage12a2_energy_ports.py']
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    sources={p.relative_to(ROOT).as_posix():sha(p) for p in files}
    modes=[]; runs=[]; histories={}
    for n in (8,16,32):
        r=m.mode_case(n); histories[f'mode_{n}']=r.pop('samples'); modes.append({'segments':n,**r})
    cases=[(8,.0002,'taut_only_candidate'),(8,.0001,'taut_only_candidate'),(8,.00005,'taut_only_candidate'),(16,.0001,'taut_only_candidate'),(32,.0001,'taut_only_candidate'),(64,.00005,'taut_only_candidate'),(128,.000025,'taut_only_candidate'),(256,.0000125,'taut_only_candidate'),(256,.00000625,'taut_only_candidate'),(8,.0001,'legacy')]
    for n,dt,law in cases:
        print(f'pickup N={n}, dt={dt}, law={law}',flush=True)
        r=m.pickup_case(n,dt,law); key=f'pickup_{n}_{dt}_{law}'; histories[key]=r.pop('samples')
        runs.append({'segments':n,'force_law':law,'configuration':asdict(m.Configuration(segments=n,force_law=law)),**r})
    find=lambda n,dt:next(r for r in runs if r['segments']==n and r['dt_s']==dt and r['force_law']=='taut_only_candidate')
    mesh_coarse,mesh_fine=find(128,.000025),find(256,.0000125)
    finest=find(256,.00000625)
    mesh_error=abs(mesh_fine['peak_tension_n']/mesh_coarse['peak_tension_n']-1)
    time_error=abs(finest['peak_tension_n']/mesh_fine['peak_tension_n']-1)
    gates={'analytic_mode_error':all(r['maximum_final_position_error_m']<1e-9 for r in modes),
        'bounded_energy_error':all(r['maximum_energy_residual_j']<1e-4 for r in runs),
        'momentum_closure':all(r['maximum_momentum_residual_n_s']<1e-10 for r in runs),
        'nonnegative_dissipation':all(r['dissipation_j']>=0 for r in runs),
        'finest_peak_time_difference_below_half_percent':time_error<.005,
        'finest_peak_mesh_difference_below_five_percent':mesh_error<.05,
        'sources_unchanged':all(sha(ROOT/p)==h for p,h in sources.items())}
    report={'status':'FIXED_MATERIAL_BENCHMARK_QUALIFIED' if all(gates.values()) else 'FIXED_MATERIAL_QUALIFICATION_INCOMPLETE',
        'timeline_enabled':False,'hardware_predictive':False,'stage12a3_complete':False,'acceptance':gates,
        'thresholds':{'mode_position_m':1e-9,'energy_j':1e-4,'momentum_n_s':1e-10,'peak_time_fraction':.005,'peak_mesh_fraction':.05},
        'peak_mesh_difference_fraction':mesh_error,'peak_time_difference_fraction':time_error,'source_manifest':sources,'modes':modes,'pickup_runs':runs,
        'limitations':['fixed material, no payout','prescribed test endpoints, not moving body/capstan feedback','uniform mesh, axial-only cable','toy properties, not measured rope','five percent mesh gate is numerical, not physical safety validation']}
    for name,value in [('summary.json',report),('time_histories.json',histories)]:
        (out/name).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({'status':report['status'],'acceptance':gates,'mesh_fraction':mesh_error,'time_fraction':time_error})); return 0 if all(gates.values()) else 1


if __name__=='__main__': raise SystemExit(main())
