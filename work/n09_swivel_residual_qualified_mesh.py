"""196-cell output investigation with separately verified settled initialization.

Historical instantaneous acceleration gate remains FAILED. Admission here
requires its unchanged force/load gates, two zero-disturbance 20 ms runs at
1e-7/1e-8, and the two-step independent conservative residual-energy bound.
Those prospective initialization allocations are orders below the existing
motion limits. No yaw/time/energy/force/spatial output limit changes. This
does not certify the package, longer transport/slack, keeper or N09 overall.
"""
import argparse,hashlib,json,time
from pathlib import Path
from scripts import artifact_json
from work import n09_swivel_final_mesh as final


def verify_sources(receipt):
    for file,digest in receipt['sources'].items():
        path=Path(file)
        if path.is_absolute():
            parts=path.parts;index=next((i for i,x in enumerate(parts) if x in ('work','scripts','experiments','simulation')),None)
            if index is None:raise ValueError('Recognized repository source required')
            path=Path.cwd().joinpath(*parts[index:])
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:raise ValueError('Changed source: '+str(path))


def run(output):
    if output.exists():raise ValueError('Fresh initialized spatial investigation required')
    output.mkdir();began=time.perf_counter();old=final.old
    paths=dict(static=Path('work/n09-swivel-196-prolongated-v2/196.json'),normal=Path('work/n09-swivel-196-settled-v2/summary.json'),tight=Path('work/n09-swivel-196-settled-tight-v1/summary.json'),bound=Path('work/n09-swivel-196-residual-bound-v1/summary.json'),coarse=Path('work/n09-swivel-tight-recovery-v1/summary.json'),coarse_trace=Path('work/n09-swivel-tight-recovery-v1/100-1e-08.json'),coarse_static=Path('work/n09-swivel-next-mesh-v3/100.json'))
    files=[Path(__file__),Path(final.__file__),Path(old.__file__),Path(old.base.__file__),Path(old.local.__file__),Path(old.contact.__file__),Path(old.spatial.__file__),Path(old.base.tangent.__file__),Path(old.base.response.__file__)]
    sources={**old.base.probe.initial.sources(),**{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}}
    inputs={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths.values()}
    result=dict(scope=__doc__,sources=sources,inputs=inputs,passed=False,strict_initial_acceleration_gate_passed=False,budget_s=3600,temporal_ladder=[1e-6,3e-7,1e-7])
    (output/'protocol.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    try:
        data={k:json.loads(p.read_bytes()) for k,p in paths.items() if k not in ('coarse_trace','coarse_static')};eq=data['static']['equilibrium']
        if not (eq['force_residual_N']<=.001 and eq['weight_error_N']<=.002 and abs(eq['brake_reaction_Nm'])<=145.):raise ValueError('Original physical force/load gates required')
        for name in ('normal','tight','bound'):
            receipt=data[name]
            if not receipt['passed'] or not receipt['sources_unchanged'] or receipt['static_acceleration_gate_passed'] is not False:raise ValueError('Explicit passing initialization evidence and retained old failure required')
            if receipt['sources'][str(paths['static'])]!=inputs[str(paths['static'])]:raise ValueError('Same physical initial state required')
            verify_sources(receipt)
        if data['tight']['actual_requested_tolerances']!=[1e-8]*4:raise ValueError('Actual tight initialization intervals required')
        for f,h in data['tight']['tolerance_override_sources'].items():
            if hashlib.sha256(Path(f).read_bytes()).hexdigest()!=h:raise ValueError('Changed tight wrapper')
        if not data['coarse']['temporal']['passed'] or not data['coarse']['sources_unchanged']:raise ValueError('Qualified coarse temporal pair required')
        verify_sources(data['coarse'])
        m,e,s,fixed=old.load(paths['static'].parent,196)
        old.local.Prepared(m,e,s.drive,fixed).evaluate(s.drive,False)
        y,rhs,_=old.base.a.d.interval(m,s.drive,clutch_capacity=0.,brake_capacity=145.,isolated=True,fixed=fixed,environment=e,_event_probe=True)
        with old.base.response.installed():rhs(y)
        result['preparation_s']=time.perf_counter()-began;cases=[]
        for tol in result['temporal_ladder']:
            deadline=min(began+3600,time.perf_counter()+1800)
            with old.local.installed(),final.reviewed_budget():row=old.base.segmented_probe(m,e,s,fixed,tol,deadline,output/('prefix-'+str(tol)+'.json'))
            cases.append(row);(output/('196-'+str(tol)+'.json')).write_text(artifact_json.dumps(row),encoding='utf-8')
            if not row['completed'] or not row['energy_passed']:raise RuntimeError('Fine physical/heat trajectory failed')
        result['temporal']=[old.spatial.compare(m,e,a,m,e,b,temporal=True) for a,b in zip(cases,cases[1:])]
        if not all(r['passed'] for r in result['temporal']):raise RuntimeError('Two successive temporal gates required')
        cm,ce,_,_=old.load(paths['coarse_static'].parent,100);trace=json.loads(paths['coarse_trace'].read_bytes())
        result['spatial']=old.spatial.compare(cm,ce,trace,m,e,cases[-1],temporal=False);result['passed']=result['spatial']['passed']
    except Exception as error:result['failure']=repr(error)
    result.update(elapsed_s=time.perf_counter()-began,sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in {**sources,**inputs}.items()),n09_complete=False)
    result['passed'] &= result['sources_unchanged'] and result['elapsed_s']<=3600
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print({k:v for k,v in result.items() if k not in ('sources','inputs')},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args();raise SystemExit(0 if run(a.output)['passed'] else 1)
