"""Complete the retained, physically accepted V1 pair's failed restart audit.

Only the exact JSON/hybrid reconstruction repair is permitted in the parent
driver; every other parent dependency must match. No failed physical interval
is reused. A separate v2 timeout is retained, not hidden by this audit.
"""
import argparse,hashlib,json,time
from dataclasses import asdict,replace
from pathlib import Path
import numpy as np
from scripts import run_n10_mounted_runtime as parent,artifact_json,variational_restart as restart


def run(folder,output):
    if output.exists():raise ValueError('Fresh recovery output required')
    output.mkdir();began=time.perf_counter();result=dict(scope=__doc__,passed=False,budget_s=300)
    protocol=json.loads((folder/'protocol.json').read_bytes());receipt=json.loads((folder/'summary.json').read_bytes());paths=[folder/'protocol.json',folder/'summary.json',folder/'1e-08.json',folder/'1e-09.json',Path(__file__)]
    sources={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths};sources.update(restart.sources());sources[str(Path(parent.__file__))]=hashlib.sha256(Path(parent.__file__).read_bytes()).hexdigest()
    (output/'protocol.json').write_text(artifact_json.dumps(dict(**result,sources=sources)),encoding='utf-8')
    try:
        if not receipt['sources_unchanged'] or receipt.get('failure')!="ValueError('Exact tuple dimensions required')":raise ValueError('Only declared reporting failure eligible')
        old="        midpoint=restart.restore(initial,histories[1][2]['state']);commands=[dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=None,isolated=True,pneumatic_control=asdict(s.pneumatic_control))]"
        new="        raw=json.loads(artifact_json.dumps(histories[1][2]['state']))\n        midpoint=h.State(restart.restore(d.initial(m),raw['drive']),tuple(raw['modes']),raw['projection_work'],tuple(raw['events']))\n        commands=[dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=None,isolated=True,pneumatic_control=asdict(s.pneumatic_control))]"
        for file,digest in protocol['sources'].items():
            path=Path(file);data=path.read_bytes()
            if path.resolve()==Path(parent.__file__).resolve():
                text=data.decode().replace('\r\n','\n')
                if text.count(new)!=1:raise ValueError('Exact reviewed driver repair required')
                original=text.replace(new,old);allowed={hashlib.sha256(x.encode()).hexdigest() for x in (original,original.replace('\n','\r\n'))}
                if digest not in allowed:raise ValueError('Parent driver changed beyond restart repair')
            elif hashlib.sha256(data).hexdigest()!=digest:raise ValueError('Changed physical parent source: '+file)
        m,s=parent.fixture.Tests().fixture('compiled');m=replace(m,pneumatic=replace(m.pneumatic,friction_coefficient=0.));env=parent.environment.Environment(m.mechanical,())
        if artifact_json.normalize(asdict(m))!=protocol['model']:raise ValueError('Exact original physical model required')
        runs=[json.loads((folder/(str(t)+'.json')).read_bytes()) for t in (1e-8,1e-9)]
        if not all(r['passed'] and len(r['rows'])==5 and len(r['audits'])==4 and all(a['completed_interval'] for a in r['audits']) for r in runs):raise ValueError('Complete accepted physical pair required')
        raw=runs[1]['rows'][2]['state'];midpoint=parent.h.State(restart.restore(parent.d.initial(m),raw['drive']),tuple(raw['modes']),raw['projection_work'],tuple(raw['events']))
        commands=[dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=None,isolated=True,pneumatic_control=asdict(s.pneumatic_control))]
        E0=runs[1]['rows'][0]['totals'][0];blob=restart.pack(m,env,midpoint,commands,dt=1e-6,energy_reference=E0);text=artifact_json.dumps(blob);(output/'midpoint.json').write_text(text,encoding='utf-8');mr,er,sr,*_=restart.unpack(text)
        if (mr,er,sr)!=(m,env,midpoint):raise ValueError('Exact restart state/model changed')
        # Cold common-mechanics preparation, counted in total wall time.
        y,rhs,_=parent.d.interval(m,sr.drive,brake_capacity=None);rhs(y)
        _,replay,audits=parent.trajectory(mr,er,sr,1e-9,began+300)
        def vec(r):
            s=r['state']['drive'];return np.r_[s['q'],s['v'],s['pneumatic_state']]
        n=m.mechanical.size;limits=np.r_[np.full(n,1e-6),np.full(n,1e-4),[1e-10,1e-5,1e-10,1e-5,1e-7,1e-4,1e-10,1e-5,1e-5,1e-5]]
        pair=np.max([abs(vec(a)-vec(b)) for a,b in zip(runs[0]['rows'],runs[1]['rows'])],axis=0)
        errors=np.max([abs(vec(a)-vec(b)) for a,b in zip(replay,runs[1]['rows'][2:])],axis=0)
        result.update(parent= str(folder),pair_errors=pair.tolist(),restart_errors=errors.tolist(),limits=limits.tolist(),passed=bool(np.all(pair<=limits) and np.all(errors<=limits)),replay=replay,audits=audits)
    except Exception as error:result['failure']=repr(error)
    result.update(sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in sources.items()),elapsed_s=time.perf_counter()-began)
    result['passed'] &= result['sources_unchanged'] and result['elapsed_s']<=300
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print({k:v for k,v in result.items() if k not in ('replay','audits')},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('parent',type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();raise SystemExit(0 if run(a.parent,a.output)['passed'] else 1)
