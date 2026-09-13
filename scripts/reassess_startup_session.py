"""Retain failed raw tuple/list parity and recheck exact canonical saved data."""
import argparse,hashlib,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import startup_session_parity as parity,startup_session as session,artifact_json


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True)
    names=[a.input/'summary.json',a.input/'manifest.json',*[a.input/f'{n}.json' for n in (120.,20.)],*[Path(f'work/r24-startup-preload-v1/1.0-{n}.json') for n in (120.,20.)]]
    paths=[Path(__file__),Path(parity.__file__),*names]
    sources={**session.sources(),**{str(q.resolve()):hashlib.sha256(q.read_bytes()).hexdigest() for q in paths}}
    (a.output/'manifest.json').write_text(artifact_json.dumps(sources));prior=json.loads((a.input/'summary.json').read_text());cases=[]
    if not prior['sources_unchanged']:raise ValueError('Cannot repair a source-drifted physical campaign')
    for limit in (120.,20.):
        saved=json.loads((a.input/f'{limit}.json').read_text());whole=saved['whole'];old=json.loads(Path(f'work/r24-startup-preload-v1/1.0-{limit}.json').read_text())['result']
        session.unpack(artifact_json.dumps(whole['session']))
        checks=dict(saved['assessment']['checks'])
        checks['historical_physical_parity']=parity.equivalent(whole['checkpoint'],old['checkpoint'])
        checks['historical_trace_parity']=parity.equivalent(whole['trace'],old['trace'])
        # Other failed checks cannot be erased by this representation repair.
        cases.append(dict(current_limit=limit,checks=checks,prior_checks=saved['assessment']['checks'],release_time=whole['release_time'],max_energy_error=whole['max_energy_error']))
    unchanged=all(hashlib.sha256(Path(q).read_bytes()).hexdigest()==h for q,h in sources.items())
    result=dict(cases=cases,sources_unchanged=unchanged,passed=unchanged and all(all(c['checks'].values()) for c in cases),scope='Canonical-JSON reassessment of frozen startup restart results. No physics rerun, source-seal migration, numerical bound change or alteration to retained failed report.')
    (a.output/'summary.json').write_text(artifact_json.dumps(result));print(artifact_json.dumps(result));raise SystemExit(0 if result['passed'] else 1)
