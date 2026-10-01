"""Sampled deformed geometry review of the new nonlinear local release."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
from scripts import artifact_json
from experiments.variational_winding import rotation
from work import n11_coupled_static as coupled,n11_coupled_clearance as clear


def validate_rows(doc,n,duration):
    rows=np.asarray(doc['rows'],dtype=float)
    if not doc['completed'] or rows.shape!=(round(duration/.01)+1,2*n+1) or not np.isfinite(rows).all():
        raise ValueError('Complete finite trajectory at the declared observation cadence required')
    return rows


def run(source,releases,output):
    if output.exists():raise ValueError('Fresh release geometry receipt required')
    receipt=json.loads((releases/'summary.json').read_bytes())
    for p in (source/'input.json',source/'design.json'):
        if receipt['source_hashes'].get(str(p.resolve()))!=hashlib.sha256(p.read_bytes()).hexdigest():raise ValueError('Release geometry input does not match trajectory ownership')
    kt=receipt['root_translation_N_m'];kr=receipt['root_rotation_Nm_rad']
    c=json.loads((source/'input.json').read_bytes());d=json.loads((source/'design.json').read_bytes());m=coupled.Model(c,d,json.loads(coupled.route.DETAIL.read_bytes()),kt,kr);eq=m.solve();n=12+m.n
    files=[source/'input.json',source/'design.json',releases/'summary.json',Path(__file__),Path(coupled.__file__),Path(clear.__file__)];cases={};output.mkdir(parents=True)
    for name in ('sideways','roll'):
        path=releases/(name+'-tight.json');files.append(path);doc=json.loads(path.read_bytes());rows=[]
        samples=validate_rows(doc,n,receipt['duration_s'])
        for j,y in enumerate(samples):
            if j%5:continue
            q=np.array(y[:n]);Rc=rotation(q[3:6])[0];Rp=rotation(q[9:12])[0]@eq['state']['person_rotation'];s=dict(eq['state']);u=eq['state']['u'].copy();u[m.active]+=q[12:]
            center=Rc.T@(m.humancom+eq['state']['translation']+q[6:9]-q[:3]);R=Rc.T@Rp
            s.update(u=u,translation=center-m.humancom,person_rotation=R,anchors=center+m.anchors@R.T,eyes=m.nodes[m.eye_ids]+u.reshape(-1,6)[m.eye_ids,:3])
            r=clear.inspect(m,s);rows.append(dict(time_s=j*.01,passed=r['passed'],hits=r['hits'],minimum_body_margin_m=min(p['margin_m'] for p in r['body_margins']),
                maximum_member_rotation_rad=float(max(np.linalg.norm(u.reshape(-1,6)[:,3:],axis=1)))))
        cases[name]=dict(completed_release=doc['completed'],samples=rows,passed=doc['completed'] and all(r['passed'] for r in rows))
        print(dict(case=name,**cases[name]),flush=True)
    r=dict(scope=__doc__,cases=cases,passed=all(r['passed'] for r in cases.values()),root_translation_N_m=kt,root_rotation_Nm_rad=kr,sample_period_s=.05,continuous_contact_qualified=False,
        source_hashes={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
    (output/'summary.json').write_text(artifact_json.dumps(r),encoding='utf-8')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--releases',type=Path,required=True);p.add_argument('--output',type=Path,required=True);x=p.parse_args();run(x.source,x.releases,x.output)
