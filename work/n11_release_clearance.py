"""Sampled clearance margins of completed rigid-frame suspension diagnostics.

Positive sampled SAT margins are not continuous collision detection or a
clearance guarantee for the separately deforming beam/frame candidate.
"""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
from scripts import artifact_json
from work import n10_mission_body_review as body
from work.n11_body_package_screen import separation


def run(source,candidate,output):
    if output.exists():raise ValueError('Fresh clearance review required')
    summary=json.loads((source/'summary.json').read_bytes());c=json.loads((candidate/'input.json').read_bytes())
    for key,value in summary['source_manifest'].items():
        path=Path(key) if Path(key).is_absolute() else body.a.restart.ROOT/key
        if hashlib.sha256(path.read_bytes()).hexdigest()!=value:raise ValueError('Changed producing source '+key)
    m,q0,P,B0,offset,parts=body.geometry(c);n=m.mechanical.size;half=np.array(c['person']['dimensions_m'])/2;results={};files=[]
    for name in summary['cases']:
        for pair in ('normal','tight'):
            path=source/(name+'-'+pair)/'frames.json';files.append(path);worst=None
            rows=json.loads(path.read_bytes())
            for row in rows:
                q=np.array(row['q']);R=body.a.w.rotation(q[3:6])[0];B=body.a.w.rotation(q[n-5:n-2])[0]
                human=q[n-8:n-5]+B@offset;orientation=B@B0.T
                for part,local,rotation,h in parts:
                    center=q[:3]+R@local
                    if np.linalg.norm(center-human)-np.linalg.norm(half)-np.linalg.norm(h)>.1:continue
                    margin=separation(human,orientation,half,center,R@rotation,h)
                    if worst is None or margin<worst['margin_m']:worst=dict(time_s=row['time'],component=part,margin_m=margin)
            results[name+'-'+pair]=dict(worst_sampled_body_margin=worst,samples=len(rows),no_sampled_overlap=worst is not None and worst['margin_m']>=0.)
    result=dict(scope=__doc__,cases=results,passed=all(r['no_sampled_overlap'] for r in results.values()),
        smallest_sampled_margin_m=min(r['worst_sampled_body_margin']['margin_m'] for r in results.values()),
        continuous_collision_detection=False,deflected_frame_clearance_qualified=False,
        hashes={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in [*files,source/'summary.json',candidate/'input.json',Path(__file__),Path(body.__file__),Path('work/n11_body_package_screen.py')]})
    output.mkdir(parents=True);(output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(result['cases'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--candidate',type=Path,required=True);p.add_argument('--output',type=Path,required=True);x=p.parse_args();run(x.source,x.candidate,x.output)
