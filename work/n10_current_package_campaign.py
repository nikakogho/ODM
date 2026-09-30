"""Bounded supported/free mission execution on the same current package input."""
import argparse,hashlib,json
from pathlib import Path
from scripts import n07_mission as mission,artifact_json


def run(parent,config,output,case,tolerance,*,maximum_step=.002,resume=None):
    if case not in ('supported','free'):raise ValueError('Named support boundary required')
    raw=config.read_bytes();c=json.loads(raw)
    c['support_mode']='guided' if case=='supported' else 'free-after-transfer'
    c['scope']=('Current listed inventory; sealed-air/equivalent-one-cell diagnostic. '+
        ('Transverse and attitude guides retained.' if case=='supported' else 'All transverse/attitude guides removed at lift start, without resetting state; unilateral launch floor remains.'))
    paths=[Path(__file__),config,parent/'final-restart.json',parent/'summary.json']
    if resume is not None:
        loaded=mission.unpack(resume)
        if loaded[5]!=c:raise ValueError('Replay must retain exact mission configuration')
        paths.append(resume)
    sources={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    result=mission.run(output,from_launch=parent,config=c,tolerance=tolerance,maximum_step=maximum_step,budget=1800.,duration=40.,resume=resume)
    meta=dict(case=case,sources=sources,sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in sources.items()),
        actual_mission_passed=result['passed'],scope=__doc__,hardware_qualified=False)
    (output/'execution.json').write_text(artifact_json.dumps(meta),encoding='utf-8')
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('parent',type=Path);p.add_argument('--config',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--case',choices=('supported','free'),required=True);p.add_argument('--tolerance',type=float,choices=(1e-7,1e-8),default=1e-7);a=p.parse_args();raise SystemExit(0 if run(a.parent,a.config,a.output,a.case,a.tolerance)['passed'] else 1)
