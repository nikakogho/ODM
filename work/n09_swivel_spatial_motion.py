"""Held-yaw temporal and spatial output checks at 16, 28 and 52 cells.

Reuse the sealed 28-cell experiment exactly. New meshes must independently
pass the same time/heat gates before spatial outputs are compared. The shared
four-cell straight inlet is not refined here. No transport/slack qualification.
"""
import argparse,hashlib,json,time
from dataclasses import asdict
from pathlib import Path
import numpy as np
from scripts import artifact_json,n09_routed_checkpoint as legacy
from work import n09_swivel_output_units_probe as base


def compare(m1,e1,a,m2,e2,b,*,temporal):
    A,B=a['samples'],b['samples'];clocks=[[r['drive']['time'] for r in x] for x in (A,B)]
    if len(A)!=len(B) or np.max(abs(np.array(clocks[0])-clocks[1]))>1e-12:raise ValueError('Matching output clocks required')
    observations=[]
    for mm,e,rows in ((m1.mechanical,e1,A),(m2.mechanical,e2,B)):
        values=[]
        for s in rows:
            q=np.array(s['drive']['q']);v=np.array(s['drive']['v']);hook=7+3*(mm.cells-1)
            meta=base.probe.guide.evaluate(mm,q,v,e.guide,e.order)[3]
            values.append(dict(position=np.r_[q[:3],q[mm.size-8:mm.size-5],q[hook:hook+3]],velocity=np.r_[v[:3],v[mm.size-8:mm.size-5],v[hook:hook+3]],yaw=q[mm.swivel_index],yaw_rate=v[mm.swivel_index],surface_speed=e.guide.outer_radius*v[mm.guide_index],guide_force=np.array(meta['owner_reaction_N']),receiver=e.base.springs[-1].evaluate(mm,q,v)[0][hook:hook+3],nodes=q[7:7+3*mm.cells].reshape(-1,3),node_rates=v[7:7+3*mm.cells].reshape(-1,3),knots=base.a.w.reference_knots(mm,q[6])[1:]))
        observations.append(values)
    checks={};limits=dict(position=1e-5 if temporal else .002,velocity=.005,yaw=1e-5 if temporal else .005,yaw_rate=.001 if temporal else .005,surface_speed=.005)
    for key,gate in limits.items():
        error=float(np.max(abs(np.array([s[key] for s in observations[0]])-np.array([s[key] for s in observations[1]]))))
        checks[key]=dict(error=error,gate=gate,passed=error<=gate)
    for key in ('guide_force','receiver'):
        x,y=[np.array([s[key] for s in r]) for r in observations];error=float(max(np.linalg.norm(x-y,axis=1)));gate=float(2+.005*max(np.linalg.norm(y,axis=1)))
        checks[key]=dict(error=error,gate=gate,passed=error<=gate)
    error=abs(a['peaks']['guide_load_N']-b['peaks']['guide_load_N']);gate=2+.005*b['peaks']['guide_load_N'];checks['guide_peak']=dict(error=error,gate=gate,passed=error<=gate)
    internal={}
    for key in ('nodes','node_rates'):
        errors=[]
        for x,y in zip(*observations):
            if min(x['knots'])<min(y['knots'])-1e-12 or max(x['knots'])>max(y['knots'])+1e-12:raise ValueError('Common material station domain required')
            mapped=np.array([np.interp(x['knots'],y['knots'],y[key][:,i]) for i in range(3)]).T
            errors.append(float(np.max(abs(x[key]-mapped))))
        internal[key]=max(errors)
    if temporal:
        for key,gate in (('nodes',1e-5),('node_rates',.005)):
            checks[key]=dict(error=internal[key],gate=gate,passed=internal[key]<=gate)
    return dict(passed=all(r['passed'] for r in checks.values()),checks=checks,internal_discrepancy=internal,scope='temporal' if temporal else 'engineering spatial outputs; internal shape/rates separately reported')


def run(static_folder,parent,output):
    if output.exists():raise ValueError('Fresh spatial motion experiment required')
    output.mkdir();began=time.perf_counter();manifest={**base.probe.initial.sources(),**{str(Path(p)):hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in (__file__,base.__file__,base.probe.__file__,base.tangent.__file__,base.response.__file__)}}
    inputs={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (static_folder/'summary.json',*[static_folder/(str(n)+'.json') for n in (16,28,52)],parent/'summary.json',parent/'probe-1e-07.json',parent/'probe-1e-08.json')}
    result=dict(scope=__doc__,passed=False,sources=manifest,inputs=inputs,budget_s=1800,temporal={},spatial=[])
    (output/'protocol.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    try:
        stat=json.loads((static_folder/'summary.json').read_bytes());par=json.loads((parent/'summary.json').read_bytes())
        if not stat['passed'] or not par['passed']:raise ValueError('Accepted static and middle-mesh temporal parent required')
        for receipt in (stat,par):
            if any(hashlib.sha256(Path(p).read_bytes()).hexdigest()!=h for p,h in receipt['source_manifest'].items()):raise ValueError('Changed parent source')
        completed={}
        for n in (28,16,52):
            fixture=json.loads((static_folder/(str(n)+'.json')).read_bytes())
            c,m,e,s,fixed,_=base.probe.initial.seed(contact_cells=fixture['contact_cells'],free_cells=fixture['free_cells'])
            if artifact_json.normalize(c)!=fixture['input'] or list(fixed)!=fixture['fixed']:raise ValueError('Exact supported receiver fixture required')
            e=base.a.restart.restore(legacy.native_template(e),fixture['environment']);s=base.a.restart.restore(legacy.native_template(s),fixture['state'])
            if artifact_json.normalize(asdict(m))!=fixture['model']:raise ValueError('Exact rebuilt mesh model required')
            cases=[]
            if n==28:
                cases=[json.loads((parent/('probe-'+str(t)+'.json')).read_bytes()) for t in (1e-7,1e-8)]
                expected=artifact_json.normalize(asdict(s));expected['drive']['v'][m.mechanical.swivel_index]=1.
                if any(c['initial_state']!=expected for c in cases):raise ValueError('Middle mesh must exactly reuse parent physical initial state')
            else:
                y,rhs,_=base.a.d.interval(m,s.drive,request=0.,clutch_capacity=0.,brake_capacity=145.,isolated=True,fixed=fixed,environment=e,_event_probe=True);rhs(y)
                for tol in (1e-7,1e-8):
                    row=base.segmented_probe(m,e,s,fixed,tol,began+1800,output/(str(n)+'-prefix-'+str(tol)+'.json'));cases.append(row)
                    (output/(str(n)+'-'+str(tol)+'.json')).write_text(artifact_json.dumps(row),encoding='utf-8')
                    if not row['completed'] or not row['energy_passed']:raise RuntimeError('Mesh temporal trajectory failed')
            verdict=compare(m,e,cases[0],m,e,cases[1],temporal=True);result['temporal'][str(n)]=verdict
            if not verdict['passed']:raise RuntimeError('Mesh temporal comparison failed')
            completed[n]=(m,e,cases[1]);print(dict(cells=n,temporal_passed=True,elapsed_s=time.perf_counter()-began),flush=True)
        result['spatial']=[compare(*completed[n],*completed[k],temporal=False) for n,k in ((16,28),(28,52))]
        result['passed']=all(r['passed'] for r in result['spatial'])
    except Exception as error:result['failure']=repr(error)
    result.update(elapsed_s=time.perf_counter()-began,sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in {**manifest,**inputs}.items()))
    result['passed'] &= result['sources_unchanged'] and result['elapsed_s']<=1800
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print({k:v for k,v in result.items() if k not in ('sources','inputs')},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('static',type=Path);p.add_argument('parent',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();raise SystemExit(0 if run(a.static,a.parent,a.output)['passed'] else 1)
