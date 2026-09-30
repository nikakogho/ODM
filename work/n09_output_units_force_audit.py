"""Force-output audit of the accepted output-scaled held-yaw campaign.

Reuses the previously declared N-output-v1 force gates. Not spatial,
long-duration, moving-material or physical qualification.
"""
import argparse,hashlib,json
from pathlib import Path
from dataclasses import asdict
import numpy as np
from scripts import artifact_json,n09_routed_checkpoint as legacy
from work import n09_swivel_output_units_probe as campaign


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def run(initial,folder,output,*,continuation=False):
    if output.exists():raise ValueError('Fresh force audit required')
    saved=json.loads((folder/'summary.json').read_bytes())
    if not saved['passed'] or not saved['sources_unchanged']:raise ValueError('Accepted temporal campaign required')
    for p,h in saved['source_manifest'].items():
        if sha(p)!=h:raise ValueError('Changed physical/campaign source: '+p)
    if sha(initial)!=saved['initial_sha256' if continuation else 'input_sha256']:raise ValueError('Original initial fixture required')
    fixture=json.loads(initial.read_bytes());_,m,e,s,_,_=campaign.probe.initial.seed()
    if artifact_json.normalize(asdict(m.mechanical))!=fixture['model']['mechanical']:raise ValueError('Same mechanical model required')
    e=campaign.a.restart.restore(legacy.native_template(e),fixture['environment'])
    files=[folder/(('continue-' if continuation else 'probe-')+str(t)+'.json') for t in (1e-7,1e-8)]
    rows=[json.loads(p.read_bytes()) for p in files]
    if not all(r['completed'] and r['energy_passed'] for r in rows):raise ValueError('Accepted histories required')
    if not continuation and rows[0]['initial_state']!=rows[1]['initial_state']:raise ValueError('Matching accepted initial states required')
    if continuation and not saved['restart']['passed']:raise ValueError('Accepted unbroken parent/restart pair required')
    clocks=[np.array([s['drive']['time'] for s in r['samples']]) for r in rows]
    if clocks[0].shape!=clocks[1].shape or max(abs(clocks[0]-clocks[1]))>1e-12:raise ValueError('Matching clocks required')
    measurements=[];mm=m.mechanical;hook=7+3*(mm.cells-1)
    for row in rows:
        values=[]
        for sample in row['samples']:
            q=np.array(sample['drive']['q']);v=np.array(sample['drive']['v'])
            meta=campaign.probe.guide.evaluate(mm,q,v,e.guide,e.order)[3]
            values.append(dict(guide=meta['owner_reaction_N'],receiver=e.base.springs[-1].evaluate(mm,q,v)[0][hook:hook+3]))
        measurements.append(values)
    checks={}
    for key in ('guide','receiver'):
        a,b=[np.array([r[key] for r in values]) for values in measurements]
        error=float(max(np.linalg.norm(a-b,axis=1)));gate=float(2+.005*max(np.linalg.norm(b,axis=1)))
        checks[key+'_force_vector_N']=dict(error=error,gate=gate,passed=error<=gate)
    peaks=[max(i['accepted_midpoint_diagnostic_peaks']['guide_load_N'] for i in row['intervals']) if continuation else row['peaks']['guide_load_N'] for row in rows]
    error=abs(peaks[0]-peaks[1]);gate=2+.005*peaks[1]
    checks['guide_load_global_peak_N']=dict(error=error,gate=gate,passed=error<=gate)
    result=dict(scope=__doc__,passed=all(c['passed'] for c in checks.values()),checks=checks,samples=len(clocks[0]),duration_s=float(clocks[0][-1]-clocks[0][0]),
        inputs={str(p):sha(p) for p in (initial,folder/'summary.json',*files)},driver_sha256=sha(__file__),spatial_qualified=False,physical_validation=False)
    output.mkdir();(output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(artifact_json.dumps(result),flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('initial',type=Path);p.add_argument('campaign',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--continuation',action='store_true');a=p.parse_args();raise SystemExit(0 if run(a.initial,a.campaign,a.output,continuation=a.continuation)['passed'] else 1)
