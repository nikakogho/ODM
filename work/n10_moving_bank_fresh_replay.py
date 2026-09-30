"""Fresh-process exact replay of the accepted four-piston midpoint."""
import hashlib,json,time
from pathlib import Path
from scripts import run_n10_moving_bank as run,artifact_json


def replay():
    parent=Path('work/n10-moving-bank-reference-v1');output=Path('work/n10-moving-bank-fresh-replay-v2')
    if output.exists():raise ValueError('Fresh replay output required')
    output.mkdir();began=time.perf_counter();protocol=json.loads((parent/'protocol.json').read_bytes());receipt=json.loads((parent/'summary.json').read_bytes())
    if not receipt['passed'] or not receipt['sources_unchanged']:raise ValueError('Accepted trajectory parent required')
    for p,digest in protocol['sources'].items():
        if hashlib.sha256(Path(p).read_bytes()).hexdigest()!=digest:raise ValueError('Changed physical source: '+p)
    files=[parent/x for x in ('midpoint.json','protocol.json','summary.json','1e-09.json')]+[Path(__file__)]
    hashes={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    result=dict(passed=False,scope=__doc__,budget_s=600,inputs=hashes)
    try:
        m,e,s,*_=run.restart.unpack((parent/'midpoint.json').read_text(encoding='utf-8'))
        expected=json.loads((parent/'1e-09.json').read_bytes())['rows'][2:]
        if artifact_json.normalize(run.asdict(s))!=expected[0]['state']:raise ValueError('Exact midpoint required')
        # Compile/evaluate the actual saved free-mode RHS before starting the
        # per-interval budget. Preparation still counts in the 600 s campaign.
        # This is read-only warm-up, not an accepted physical time step.
        if s.drive.mode!='free' or s.modes!=(2,2):raise ValueError('Explicit zero-friction free-mode replay scope')
        stamp=time.perf_counter();before=run.asdict(s)
        y,rhs,finish=run.d.interval(m,s.drive,request=0.,clutch_capacity=0.,brake_capacity=None,isolated=True,environment=e)
        rhs(y);run.h.system(m,s.drive,e)
        if run.asdict(s)!=before or finish(y,0.)!=s.drive:raise ValueError('Preparation must not change physical state')
        result['preparation_s']=time.perf_counter()-stamp
        _,rows,audits=run.trajectory(m,e,s,1e-9,began+600)
        checks=[artifact_json.normalize(a['state'])==b['state'] for a,b in zip(rows,expected)]
        result.update(passed=len(rows)==len(expected) and all(checks),exact_full_states=checks,rows=rows,audits=audits)
    except Exception as error:result['failure']=repr(error)
    result.update(sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==v for p,v in {**protocol['sources'],**hashes}.items()),elapsed_s=time.perf_counter()-began)
    result['passed'] &= result['sources_unchanged'] and result['elapsed_s']<=600
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print({k:v for k,v in result.items() if k not in ('rows','audits','inputs')},flush=True)


if __name__=='__main__':replay()
