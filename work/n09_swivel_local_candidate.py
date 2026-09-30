"""Equivalence-gated local Newton probes for the failed fine spatial mesh.

No changed physical force, contact, tolerance or output gate. Reuse accepted
16/28-cell histories; qualify the 52-cell time pair before spatial comparison.
"""
import argparse,hashlib,json,time
from dataclasses import replace
from pathlib import Path
import numpy as np
from scripts import artifact_json,n09_routed_checkpoint as legacy
from work import n09_swivel_output_units_probe as base,n09_swivel_local_jacobian as local,n09_swivel_local_contact as contact,n09_swivel_spatial_motion as spatial


def load(folder,n):
    d=json.loads((folder/(str(n)+'.json')).read_bytes());_,m,e,s,fixed,_=base.probe.initial.seed(contact_cells=d['contact_cells'],free_cells=d['free_cells'])
    e=base.a.restart.restore(legacy.native_template(e),d['environment']);s=base.a.restart.restore(legacy.native_template(s),d['state']);return m,e,s,fixed


def run(static,parent,coarse,output):
    if output.exists():raise ValueError('Fresh local candidate required')
    output.mkdir();began=time.perf_counter();paths=(__file__,local.__file__,contact.__file__,spatial.__file__,base.__file__,base.tangent.__file__,base.response.__file__)
    sources={**base.probe.initial.sources(),**{str(Path(p)):hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in paths}}
    inputs={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (*[static/(str(n)+'.json') for n in (16,28,52)],parent/'summary.json',parent/'probe-1e-08.json',coarse/'summary.json',coarse/'16-1e-08.json')}
    result=dict(scope=__doc__,passed=False,budget_s=1800,sources=sources,inputs=inputs,equivalence=[])
    (output/'protocol.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    try:
        baseline=json.loads((coarse/'summary.json').read_bytes());mid=json.loads((parent/'summary.json').read_bytes())
        if not baseline['temporal']['16']['passed'] or not mid['passed']:raise ValueError('Accepted reused temporal pairs required')
        for receipt,key in ((baseline,'sources'),(mid,'source_manifest')):
            if any(hashlib.sha256(Path(p).read_bytes()).hexdigest()!=h for p,h in receipt[key].items()):raise ValueError('Changed reused source')
        m,e,s,fixed=load(static,52);old=base.tangent.Prepared(m,e,s.drive,fixed);new=local.Prepared(m,e,s.drive,fixed)
        for angle,speed in ((0.,1.),(.002,-.4),(-.002,.4)):
            q=np.array(s.drive.q);v=np.array(s.drive.v);q[m.mechanical.swivel_index]+=angle;v[m.mechanical.swivel_index]=speed;state=replace(s.drive,q=tuple(q),v=tuple(v))
            stamp=time.perf_counter();A=old.evaluate(state,False);old_s=time.perf_counter()-stamp;stamp=time.perf_counter();B=new.evaluate(state,False);new_s=time.perf_counter()-stamp
            err=float(np.linalg.norm(A-B)/max(1.,np.linalg.norm(A)));row=dict(angle=angle,speed=speed,relative_matrix_error=err,gate=1e-8,passed=err<=1e-8,old_wall_s=old_s,new_wall_s=new_s);result['equivalence'].append(row);print(row,flush=True)
            if not row['passed']:raise RuntimeError('Local Newton equivalence failed')
        y,rhs,_=base.a.d.interval(m,s.drive,request=0.,clutch_capacity=0.,brake_capacity=145.,isolated=True,fixed=fixed,environment=e,_event_probe=True);rhs(y)
        cases=[]
        for tol in (1e-7,1e-8):
            with local.installed():row=base.segmented_probe(m,e,s,fixed,tol,began+1800,output/('52-prefix-'+str(tol)+'.json'))
            cases.append(row);(output/('52-'+str(tol)+'.json')).write_text(artifact_json.dumps(row),encoding='utf-8')
            if not row['completed'] or not row['energy_passed']:raise RuntimeError('Fine mesh physical/heat integration failed')
        result['temporal']=spatial.compare(m,e,cases[0],m,e,cases[1],temporal=True)
        if not result['temporal']['passed']:raise RuntimeError('Fine mesh temporal output gate failed')
        m16,e16,_,_=load(static,16);m28,e28,_,_=load(static,28)
        c16=json.loads((coarse/'16-1e-08.json').read_bytes());c28=json.loads((parent/'probe-1e-08.json').read_bytes())
        result['spatial']=[spatial.compare(m16,e16,c16,m28,e28,c28,temporal=False),spatial.compare(m28,e28,c28,m,e,cases[1],temporal=False)]
        result['passed']=all(r['passed'] for r in result['spatial'])
    except Exception as error:result['failure']=repr(error)
    result.update(elapsed_s=time.perf_counter()-began,sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in {**sources,**inputs}.items()))
    result['passed'] &= result['sources_unchanged'] and result['elapsed_s']<=1800
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print({k:v for k,v in result.items() if k not in ('sources','inputs')},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('static',type=Path);p.add_argument('parent',type=Path);p.add_argument('coarse',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();raise SystemExit(0 if run(a.static,a.parent,a.coarse,a.output)['passed'] else 1)
