"""One isolated 196-cell spatial decision with a prospective temporal ladder.

128 contact + 64 free + 4 inlet cells. Two successive temporal comparisons at
1e-6, 3e-7, 1e-7 must pass the SAME existing output/internal-rate/energy gates.
This replaces blind insistence on a particular solver tolerance with tested
physical accuracy, not a looser acceptance gate. 1800 s/case, 3600 s total;
1200 s/interval including retries. No unrelated source edits during the run.
"""
import argparse,hashlib,json,time
from dataclasses import asdict
from pathlib import Path
from contextlib import contextmanager
from scripts import artifact_json
from work import n09_swivel_local_candidate as old


@contextmanager
def reviewed_budget():
    stiff=old.base.probe.stiff;original=stiff.advance
    def advance(*args,heat_refinements=1,**kwargs):
        requested=kwargs.get('tolerance',1e-8);limit=10*requested;began=time.perf_counter();attempts=[];budget=stiff.EvaluationBudget(wall_s=1200.)
        for attempt in range(heat_refinements+1):
            tol=requested*10.**(-attempt);remaining=1200-(time.perf_counter()-began)
            if tol<1e-11 or remaining<=0:raise RuntimeError('Reviewed interval budget/tolerance boundary')
            try:end,row=stiff._advance(*args,**{**kwargs,'tolerance':tol},heat_error_limit=limit,wall_budget=remaining,_budget=budget)
            except stiff.HeatConsistencyError as error:
                attempts.append(error.audit)
                if attempt==heat_refinements:raise
                continue
            row.update(accepted_attempt_calls=row['calls'],numerical_attempts=[*attempts,dict(accepted=True,tolerance=tol,heat_limit_J=limit,heat_error_J=row['heat_quadrature_correction_J'])],requested_tolerance=requested,elapsed_s=time.perf_counter()-began,evaluation_counts_including_retries=budget.counts.copy(),reviewed_wall_budget_s=1200.)
            row['calls']+=sum(a['calls'] for a in attempts);return end,row
    stiff.advance=advance
    try:yield
    finally:stiff.advance=original


def run(parent,static,output):
    if output.exists():raise ValueError('Fresh final-mesh comparison required')
    output.mkdir();began=time.perf_counter();sources={**old.base.probe.initial.sources(),**{str(Path(p)):hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in (__file__,old.__file__,old.base.__file__,old.local.__file__,old.contact.__file__,old.spatial.__file__,old.base.tangent.__file__,old.base.response.__file__)}}
    inputs={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (parent/'summary.json',parent/'100-1e-08.json',static/'100.json')}
    result=dict(scope=__doc__,sources=sources,inputs=inputs,passed=False,budget_s=3600,temporal_ladder=[1e-6,3e-7,1e-7])
    (output/'protocol.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    try:
        receipt=json.loads((parent/'summary.json').read_bytes())
        if not receipt['temporal']['passed'] or not receipt['sources_unchanged']:raise ValueError('Qualified 100-cell time parent required')
        # Parent helper paths may be absolute in the original checkout. Their
        # file contents are required to match this isolated copy exactly.
        root=Path.cwd()
        for file,digest in receipt['sources'].items():
            path=Path(file)
            if path.is_absolute():
                parts=path.parts;index=next((i for i,x in enumerate(parts) if x in ('work','scripts','experiments','simulation')),None)
                if index is None:raise ValueError('Recognized repository parent path required')
                path=root.joinpath(*parts[index:])
            if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:raise ValueError('Changed parent source: '+str(path))
        c,m,e,s,fixed,report=old.base.probe.initial.seed(contact_cells=128,free_cells=64)
        s,equilibrium=old.base.probe.initial.solve(m,e,s,fixed,budget_s=600)
        (output/'196.json').write_text(artifact_json.dumps(dict(contact_cells=128,free_cells=64,cells=m.mechanical.cells,input=c,model=asdict(m),environment=asdict(e),state=asdict(s),fixed=fixed,report=report,equilibrium=equilibrium)),encoding='utf-8')
        if not equilibrium['passed']:raise RuntimeError('Fine-mesh equilibrium gate failed')
        old.local.Prepared(m,e,s.drive,fixed).evaluate(s.drive,False)
        y,rhs,_=old.base.a.d.interval(m,s.drive,clutch_capacity=0.,brake_capacity=145.,isolated=True,fixed=fixed,environment=e,_event_probe=True)
        with old.base.response.installed():rhs(y)
        result['preparation_s']=time.perf_counter()-began;cases=[]
        for tol in result['temporal_ladder']:
            deadline=min(began+3600,time.perf_counter()+1800)
            with old.local.installed(),reviewed_budget():row=old.base.segmented_probe(m,e,s,fixed,tol,deadline,output/('prefix-'+str(tol)+'.json'))
            cases.append(row);(output/('196-'+str(tol)+'.json')).write_text(artifact_json.dumps(row),encoding='utf-8')
            if not row['completed'] or not row['energy_passed']:raise RuntimeError('Fine physical/heat trajectory failed')
        result['temporal']=[old.spatial.compare(m,e,a,m,e,b,temporal=True) for a,b in zip(cases,cases[1:])]
        if not all(r['passed'] for r in result['temporal']):raise RuntimeError('Two successive temporal gates required')
        mm,ee,_,_=old.load(static,100);a=json.loads((parent/'100-1e-08.json').read_bytes());result['spatial']=old.spatial.compare(mm,ee,a,m,e,cases[-1],temporal=False);result['passed']=result['spatial']['passed']
    except Exception as error:result['failure']=repr(error)
    result.update(sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in {**sources,**inputs}.items()),elapsed_s=time.perf_counter()-began)
    result['passed'] &= result['sources_unchanged'] and result['elapsed_s']<=3600
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print({k:v for k,v in result.items() if k not in ('sources','inputs')},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('parent',type=Path);p.add_argument('static',type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();raise SystemExit(0 if run(a.parent,a.static,a.output)['passed'] else 1)
