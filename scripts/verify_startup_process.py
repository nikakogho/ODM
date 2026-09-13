"""Verify a saved startup resumes identically in a fresh Python interpreter."""
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import startup_session as session,startup_preload as runner,artifact_json


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True)
    paths=[Path(__file__),a.input];sources={**session.sources(),**{str(q.resolve()):hashlib.sha256(q.read_bytes()).hexdigest() for q in paths}}
    (a.output/'manifest.json').write_text(artifact_json.dumps(sources))
    text=a.input.read_text();q=session.unpack(text)[-1]
    expected=runner.run(resume=text,current_limit=q['current_limit'],dt_scale=q['dt_scale'],pause_after_steps=3)
    program="import sys; from scripts import startup_session as s,startup_preload as r; text=sys.stdin.read(); q=s.unpack(text)[-1]; result=r.run(resume=text,current_limit=q['current_limit'],dt_scale=q['dt_scale'],pause_after_steps=3); print(result['session']['sha256'])"
    try:
        child=subprocess.run([sys.executable,'-c',program],input=text,text=True,capture_output=True,timeout=90,check=True)
        unchanged=all(hashlib.sha256(Path(q).read_bytes()).hexdigest()==h for q,h in sources.items())
        report=dict(passed=child.stdout.strip()==expected['session']['sha256'] and unchanged,sources_unchanged=unchanged,expected_sha256=expected['session']['sha256'],subprocess_sha256=child.stdout.strip(),input_phase=q['phase'],input_quiet_since=q['quiet_since'],output_phase=expected['session']['payload']['supervisor']['phase'],output_quiet_since=expected['session']['payload']['supervisor']['quiet_since'],interpreter=sys.executable,scope='Three actual nonlinear control steps from a saved startup session in a fresh Python process, not fresh-machine installation qualification.')
        (a.output/'summary.json').write_text(artifact_json.dumps(report));print(artifact_json.dumps(report));raise SystemExit(0 if report['passed'] else 1)
    except Exception as exc:
        (a.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc))));raise
