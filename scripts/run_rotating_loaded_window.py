"""Prospective longer anchored rotating window; not a travel qualification."""
import argparse, hashlib, time, unittest, sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import ideal_supported_inventory as fixture, run_inventory_kernel as compiled
from scripts import artifact_json, ale_port_checkpoint as checkpoint


def case(n, mode, method, step, advance):
    m, initial, duty, info = fixture.initial(n)
    requested = duty - (.01 if mode == 'powered' else 0.)
    state = initial.copy(); reports = []; samples = [initial.tolist()]
    # Same two physical intervals for both solvers. State and heat persist;
    # signed numerical defect is accumulated against one original energy.
    for _ in range(2):
        state, report = advance(m, state, .005, clutch=True, caps=(150.,0.),
            duty=requested, maximum_step=step, method=method, tolerance=1e-9)
        reports.append(report); samples.append(state.tolist())
    before = fixture.current.evaluate(m, initial, requested, (150.,0.))[1]
    after = fixture.current.evaluate(m, state, requested, (150.,0.))[1]
    defect = sum(r['numerical_defect'] for r in reports)
    return dict(cells=n, mode=mode, method=method, maximum_step=step,
        initial=info, final=state.tolist(), samples=samples, reports=reports,
        height=float(state[1]-initial[1]), vertical_speed=float(state[10]),
        current=float(state[24+6*n]), rotation=state[3:6].tolist(),
        energy_error=float(after['accounted']+defect-before['accounted']),
        closure_error=float(max(abs(after['closure']))),
        anchor_reaction=after['anchor_reaction'].tolist(),
        maximum_clutch=max(r['maximum_load'][0] for r in reports),
        wall_s=sum(r['elapsed_s'] for r in reports))


if __name__ == '__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists(): parser.error('Fresh output required')
    args.output.mkdir(parents=True)
    files=[Path(__file__),Path(fixture.__file__),Path(compiled.__file__),Path(compiled.k.__file__),Path(compiled.interval.__file__)]
    sources={**checkpoint.sources(),**{str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}}
    limits=dict(energy=1e-6, closure=1e-9, spatial_body_endpoint=1e-4,
                temporal_full_state=1e-5, current=100., extra_powered_rise=1e-10)
    (args.output/'manifest.json').write_text(artifact_json.dumps(dict(sources=sources,
        runtime=checkpoint.runtime(), limits=limits, duration=.01, clutch_capacity=150.,
        scope='Ideal anchor, 160kg dry, rotating inventory, full EA2.5MN; 150Nm is an assumed test capacity, not a verified component. No claim of useful travel.')))
    rows=[]
    try:
        fast,advance=compiled.adapters(); m,y,duty,_=fixture.initial(8)
        start=time.perf_counter(); fast.evaluate(m,y,duty,(150.,0.)); warmup=time.perf_counter()-start
        for mode in ('hold','powered'):
            for n,method,step in [(8,'Radau',.001),(16,'Radau',.001),(16,'Radau',.0005),(16,'RK45',.000002)]:
                row=case(n,mode,method,step,advance);rows.append(row)
                (args.output/f'{mode}-{n}-{method}-{step}.json').write_text(artifact_json.dumps(row))
                print({k:v for k,v in row.items() if k not in ('initial','final','samples')},flush=True)
        spatial=max(float(max(abs(np.array(rows[i]['final'][:24])-rows[i+1]['final'][:24]))) for i in (0,4))
        temporal=max(float(max(abs(np.array(rows[i+1]['final'])-rows[j]['final']))) for i in (0,4) for j in (i+2,i+3))
        with (args.output/'tests.log').open('w') as log:
            tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(['scripts.test_carrier_locked_interval','scripts.test_ideal_anchor','scripts.test_ideal_supported_inventory']))
        checks=dict(energy=max(abs(r['energy_error']) for r in rows)<limits['energy'],
            closure=max(r['closure_error'] for r in rows)<limits['closure'],
            spatial=spatial<limits['spatial_body_endpoint'], temporal=temporal<limits['temporal_full_state'],
            current=max(abs(r['current']) for r in rows)<limits['current'],
            powered_rise=rows[5]['height']>rows[1]['height']+limits['extra_powered_rise'],
            capacity=all(r['maximum_clutch']<150. for r in rows),
            tests=tests.wasSuccessful(), sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in sources.items()))
        result=dict(passed=all(checks.values()),checks=checks,spatial=spatial,temporal=temporal,warmup_s=warmup,tests_run=tests.testsRun)
        (args.output/'summary.json').write_text(artifact_json.dumps(result));print(result,flush=True)
        raise SystemExit(0 if result['passed'] else 1)
    except Exception as exc:
        (args.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc),completed_cases=len(rows))));raise
