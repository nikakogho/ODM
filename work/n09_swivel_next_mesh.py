"""Bounded next mesh after nonlinear yaw-rate spatial failure.

100 cells = 4 inlet + 64 contact + 32 free. Same material/force/output gates.
Allow 300 s per interval, 1800 s total, because 52 cells now complete and
local Newton equivalence is established. This is a cost review, not a pass.
"""
import argparse,hashlib,json,time
from pathlib import Path
from dataclasses import asdict
from contextlib import contextmanager
from scripts import artifact_json,n09_mesh_bound_provenance as provenance
from work import n09_swivel_local_candidate as old


@contextmanager
def reviewed_budget():
    stiff=old.base.probe.stiff;original=stiff.advance
    def advance(*args,heat_refinements=1,**kwargs):
        requested=kwargs.get('tolerance',1e-8);limit=10*requested;began=time.perf_counter();attempts=[];budget=stiff.EvaluationBudget(wall_s=300.)
        for attempt in range(heat_refinements+1):
            tol=requested*10.**(-attempt);remaining=300-(time.perf_counter()-began)
            if tol<1e-11 or remaining<=0:raise RuntimeError('Reviewed interval budget/tolerance boundary')
            try:end,row=stiff._advance(*args,**{**kwargs,'tolerance':tol},heat_error_limit=limit,wall_budget=remaining,_budget=budget)
            except stiff.HeatConsistencyError as error:
                attempts.append(error.audit)
                if attempt==heat_refinements:raise
                continue
            row.update(accepted_attempt_calls=row['calls'],numerical_attempts=[*attempts,dict(accepted=True,tolerance=tol,heat_limit_J=limit,heat_error_J=row['heat_quadrature_correction_J'])],requested_tolerance=requested,elapsed_s=time.perf_counter()-began,evaluation_counts_including_retries=budget.counts.copy(),reviewed_wall_budget_s=300.)
            row['calls']+=sum(a['calls'] for a in attempts);return end,row
    stiff.advance=advance
    try:yield
    finally:stiff.advance=original


def run(static,parent,output):
    if output.exists():raise ValueError('Fresh next-mesh run required')
    output.mkdir();began=time.perf_counter();sources={**old.base.probe.initial.sources(),**{str(Path(p)):hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in (__file__,old.__file__,old.base.__file__,old.local.__file__,old.contact.__file__,old.spatial.__file__,old.base.tangent.__file__,old.base.response.__file__)}}
    sources[str(Path(provenance.__file__))]=hashlib.sha256(Path(provenance.__file__).read_bytes()).hexdigest()
    inputs={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (static/'52.json',parent/'summary.json',parent/'52-1e-08.json')};result=dict(scope=__doc__,sources=sources,inputs=inputs,passed=False,budget_s=1800)
    (output/'protocol.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    try:
        receipt=json.loads((parent/'summary.json').read_bytes())
        if not receipt['temporal']['passed'] or not receipt['sources_unchanged']:raise ValueError('Qualified temporal parent required')
        changes=[p for p,h in receipt['sources'].items() if hashlib.sha256(Path(p).read_bytes()).hexdigest()!=h]
        if any(not provenance.accepts(p,receipt['sources'][p]) for p in changes):raise ValueError('Changed parent source outside pinned input-bound extension')
        result['parent_input_bound_handoff']=dict(pinned_revision=provenance.REV,paths=changes)
        c,m,e,s,fixed,report=old.base.probe.initial.seed(contact_cells=64,free_cells=32)
        s,equilibrium=old.base.probe.initial.solve(m,e,s,fixed,budget_s=300)
        row=dict(contact_cells=64,free_cells=32,cells=m.mechanical.cells,input=c,model=asdict(m),environment=asdict(e),state=asdict(s),fixed=fixed,report=report,equilibrium=equilibrium)
        (output/'100.json').write_text(artifact_json.dumps(row),encoding='utf-8')
        if not equilibrium['passed']:raise RuntimeError('New mesh equilibrium fails')
        y,rhs,_=old.base.a.d.interval(m,s.drive,request=0.,clutch_capacity=0.,brake_capacity=145.,isolated=True,fixed=fixed,environment=e,_event_probe=True)
        # Cold compilation is part of the TOTAL budget, not charged a second
        # time to the first physical interval. No state advances during this.
        old.local.Prepared(m,e,s.drive,fixed).evaluate(s.drive,False)
        with old.base.response.installed():rhs(y)
        result['cold_preparation_s']=time.perf_counter()-began
        cases=[]
        for tol in (1e-7,1e-8):
            with old.local.installed(),reviewed_budget():row=old.base.segmented_probe(m,e,s,fixed,tol,began+1800,output/('100-prefix-'+str(tol)+'.json'))
            cases.append(row);(output/('100-'+str(tol)+'.json')).write_text(artifact_json.dumps(row),encoding='utf-8')
            if not row['completed'] or not row['energy_passed']:raise RuntimeError('New mesh temporal/heat trajectory failed')
        result['temporal']=old.spatial.compare(m,e,cases[0],m,e,cases[1],temporal=True)
        if not result['temporal']['passed']:raise RuntimeError('New mesh temporal comparison failed')
        m0,e0,_,_=old.load(static,52);a=json.loads((parent/'52-1e-08.json').read_bytes())
        result['spatial']=old.spatial.compare(m0,e0,a,m,e,cases[1],temporal=False);result['passed']=result['spatial']['passed']
    except Exception as error:result['failure']=repr(error)
    result.update(sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in {**sources,**inputs}.items()),elapsed_s=time.perf_counter()-began)
    result['passed'] &= result['sources_unchanged'];(output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print({k:v for k,v in result.items() if k not in ('sources','inputs')},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('static',type=Path);p.add_argument('parent',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();raise SystemExit(0 if run(a.static,a.parent,a.output)['passed'] else 1)
