"""Finite two-span restart and moving-interface qualification campaign."""
import json
import hashlib
import math
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import stage12a3_joined_cable as m


def start(n,count):
    def state(lo,hi):
        def x(s): return 1.03*s+.001*math.sin(math.pi*s)
        ds=(hi-lo)/n
        return m.a.State(lo,hi,tuple((x(lo+(i+1)*ds)-x(lo+i*ds))/ds for i in range(n)),(0.,)*n,x(lo))
    cuts=tuple(.5+.04*math.sin(2*math.pi*i/count) for i in range(count+1))
    return m.Joined.start(m.a.Material(),.04/count,cuts,state(0,.5),state(.5,1))


def main():
    out=ROOT/'results/stage_12a3/joined'; out.mkdir(parents=True,exist_ok=True)
    source_manifest=m.sources(); runner_hash=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    rows=[]; samples=[]; restart_exact=True; restart_count=0
    for n in (16,32,64,128):
        count=400*n//16; run=start(n,count); baseline=run
        for tick in range(count):
            baseline=baseline.advance()
            if tick%max(1,count//40)==0:
                run=m.Joined.restore(json.loads(json.dumps(run.snapshot())))
                restart_count+=1
            run=run.advance(); restart_exact &= run==baseline
            if n==64 and tick%16==0:
                samples.append({'time':run.tick*run.dt,'material_cut':run.left.b,
                    'left_mass':run.left.inventory(run.material)['mass'],'right_mass':run.right.inventory(run.material)['mass'],
                    'join_gap':run.maximum_join_gap,'numerical_energy_defect':run.numerical_defect})
        error=0
        for state in (run.left,run.right):
            for i,x in enumerate(state.positions):
                s=state.a+i*state.ds
                exact=1.03*s+.001*math.sin(math.pi*s)*math.cos(math.pi*run.material.c*.04)
                error=max(error,abs(x-exact))
        rows.append({'cells_per_span':n,'steps':count,'maximum_position_error':error,
            'mass_error':run.maximum_mass_error,'momentum_error':run.maximum_momentum_error,'join_gap':run.maximum_join_gap,
            'interface_power_mismatch':run.maximum_interface_power_mismatch,'numerical_energy_defect':run.numerical_defect})
    gates={'exact_restarts':restart_exact,'mass_momentum_below_1e_minus_10':all(max(r['mass_error'],r['momentum_error'])<1e-10 for r in rows),
           'join_gap_below_1e_minus_10':all(r['join_gap']<1e-10 for r in rows),
           'interface_power_below_1e_minus_10':all(r['interface_power_mismatch']<1e-10 for r in rows),
           'position_refines':all(b['maximum_position_error']<.7*a['maximum_position_error'] for a,b in zip(rows,rows[1:])),
           'numerical_loss_refines':all(0<=b['numerical_energy_defect']<.7*a['numerical_energy_defect'] for a,b in zip(rows,rows[1:])),
           'finest_position_below_30_micrometres':rows[-1]['maximum_position_error']<3e-5,
           'sources_unchanged':m.sources()==source_manifest and hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==runner_hash}
    report={'status':'FINITE_JOINED_TAUT_BENCHMARK_QUALIFIED' if all(gates.values()) else 'FINITE_JOINED_TAUT_BENCHMARK_FAILED',
            'gates':gates,'refinements':rows,'restart_count':restart_count,'samples':samples,'sources':source_manifest,'runner_sha256':runner_hash,
            'timeline_enabled':False,'wound_storage_modeled':False,'slack_supported':False,'hardware_predictive':False}
    (out/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k not in ('sources','samples')}))
    return 0 if all(gates.values()) else 1


if __name__=='__main__': raise SystemExit(main())
