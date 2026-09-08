"""Changing-domain taut-wave qualification with frozen analytic error gates."""
import hashlib
import json
from pathlib import Path
import random
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import stage12a3_ale_cable as m


def main():
    out=ROOT/'results/stage_12a3/ale'; out.mkdir(parents=True,exist_ok=True)
    paths=[Path(__file__),ROOT/'src/odm_sim/stage12a3_ale_cable.py',ROOT/'src/odm_sim/stage12a2_energy_ports.py']
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    sources={p.relative_to(ROOT).as_posix():sha(p) for p in paths}
    rows=[]
    for payout in (-2,0,2):
        for n in (32,64,128,256,512):
            print(f'payout={payout}, cells={n}',flush=True); rows.append(m.wave_case(n,payout=payout))
    time_rows=[m.wave_case(512,payout=2,cfl=cfl) for cfl in (.2,.1)]
    coarse=next(r for r in rows if r['payout']==2 and r['cells']==512)
    def distance(a,b): return sum(abs(x-y) for x,y in zip(a['final_stretches'],b['final_stretches']))/512
    time_changes=[distance(coarse,time_rows[0]),distance(time_rows[0],time_rows[1])]
    rng=random.Random(120035); material=m.Material()
    state=m.State(-.5,.5,(1.03,)*16,(.2,)*16,-.515)
    max_uniform_error=0.; initial=state.inventory(material); mass=momentum=0.; max_balance=0.
    for tick in range(5000):
        dt=.0001; wa=rng.uniform(-3,3); wb=rng.uniform(-3,3)
        state,ledger=m.step(material,state,dt=dt,new_a=state.a+wa*dt,new_b=state.b+wb*dt,
            left_boundary=(1.03,.2),right_boundary=(1.03,.2))
        mass+=ledger['mass_input']; momentum+=ledger['momentum_input']; inv=state.inventory(material)
        max_balance=max(max_balance,abs(inv['mass']-initial['mass']-mass),abs(inv['momentum']-initial['momentum']-momentum))
        max_uniform_error=max(max_uniform_error,max(abs(x-1.03) for x in state.stretches),
            max(abs(v-.2) for v in state.velocities),abs(state.left_position-(1.03*state.a+.2*(tick+1)*dt)))
    fine=[r for r in rows if r['cells']==512]
    mesh_ok=True
    for payout in (-2,0,2):
        group=[r for r in rows if r['payout']==payout]
        for a,b in zip(group,group[1:]):
            for key in ('strain_l1_error','maximum_position_error','numerical_energy_defect'):
                mesh_ok &= b[key]<.7*a[key]
    gates={'mass_momentum_below_1e_minus_10':all(max(r['maximum_mass_residual'],r['maximum_momentum_residual'])<1e-10 for r in rows+time_rows),
        'mesh_refinement':mesh_ok,'finest_strain_error_below_two_percent_amplitude':all(r['strain_l1_error']<.02*.003 for r in fine),
        'finest_geometry_error_below_20_micrometres':all(r['maximum_position_error']<2e-5 for r in fine),
        'finest_numerical_loss_below_eight_percent_initial_wave_energy':all(0<=r['numerical_energy_defect']<.08*.5*100*.003**2 for r in fine),
        'no_step_energy_creation_above_roundoff':all(r['minimum_step_energy_defect']>=-1e-12 for r in rows+time_rows),
        'time_refinement_difference_reduces':time_changes[1]<.6*time_changes[0],
        'random_grid_motion_preserves_uniform_state':max_uniform_error<1e-10 and max_balance<1e-10,
        'sources_unchanged':all(sha(ROOT/p)==h for p,h in sources.items())}
    report={'status':'TAUT_ALE_BENCHMARK_QUALIFIED' if all(gates.values()) else 'TAUT_ALE_BENCHMARK_FAILED',
            'gates':gates,'waves':rows,'time_refinement':time_rows,'time_changes':time_changes,
            'random_motion_steps':5000,'random_motion_seed':120035,'random_motion_maximum_uniform_error':max_uniform_error,
            'random_motion_maximum_balance_residual':max_balance,'sources':sources,
            'timeline_enabled':False,'hardware_predictive':False,'slack_supported':False,'finite_reel_coupled':False}
    (out/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({'status':report['status'],'gates':gates,'time_changes':time_changes,'uniform_error':max_uniform_error}))
    return 0 if all(gates.values()) else 1


if __name__=='__main__': raise SystemExit(main())
