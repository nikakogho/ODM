"""Bounded S1 fixed-rest-length suspension and brace comparison."""
import argparse,copy,hashlib,json
from pathlib import Path
import numpy as np
from scripts import artifact_json,n11_tube_inventory as tubes
from work import n11_coupled_static as coupled,n11_coupled_clearance as clearance


def braced(c,d,kind):
    c=copy.deepcopy(c);d=copy.deepcopy(d);base=list(d['frame_members'])
    d['root_positions_m']=[m['start_m'] for m in base if not m['name'].endswith('_drop')]
    extra=[]
    for side in ('left','right'):
        arms={face:next(m for m in base if m['name']==f'light_{side}_{face}') for face in ('front','back')}
        drops={face:next(m for m in base if m['name']==f'light_{side}_{face}_drop') for face in ('front','back')}
        for face in ('front','back'):extra.append((f'light_{side}_{face}_diagonal',arms[face]['start_m'],drops[face]['end_m']))
        if kind=='spatial':
            extra.append((f'light_{side}_front_cross',arms['front']['start_m'],drops['back']['end_m']))
            extra.append((f'light_{side}_eye_tie',drops['front']['end_m'],drops['back']['end_m']))
    for name,p,q in extra:
        width=.025;wall=.002;mass=np.linalg.norm(np.array(q)-p)*2700*(width**2-(width-2*wall)**2)
        member=dict(name=name,start_m=p,end_m=q,outer_width_m=width,wall_m=wall,mass_kg=float(mass))
        d['frame_members'].append(member);c['package']['components'].extend(tubes.parts(member,c['package']['components'][0]))
    coupled.design.heavy.refresh(c);return c,d


def run(output):
    if output.exists():raise ValueError('Fresh S1 campaign required')
    output.mkdir(parents=True);root=Path('work/n11-light-sections-v1');detail=json.loads(coupled.route.DETAIL.read_bytes());rows=[]
    files=[Path(__file__),Path(coupled.__file__),Path(clearance.__file__),Path(tubes.__file__),coupled.route.DETAIL]
    for section,variant in [('25x2','cantilever'),('40x3','cantilever'),('50x3','cantilever'),('25x2','planar'),('25x2','spatial')]:
        source=root/section;files.extend([source/'input.json',source/'design.json']);c=json.loads((source/'input.json').read_bytes());d=json.loads((source/'design.json').read_bytes())
        if variant!='cantilever':c,d=braced(c,d,variant)
        m=coupled.Model(c,d,detail);r=m.solve();r['clearance']=clearance.inspect(m,r['state']);r['checks']['deformed_clearance']=r['clearance']['passed'];r['passed']=all(r['checks'].values())
        name=section+'-'+variant;dest=output/name;dest.mkdir()
        for label,doc in [('input',c),('design',d),('summary',r)]:(dest/(label+'.json')).write_text(artifact_json.dumps(doc),encoding='utf-8')
        row=dict(name=name,passed=r['passed'],checks=r['checks'],equipment_mass_kg=sum(p['mass_kg'] for p in c['package']['components']),
            displacement_m=r['maximum_node_displacement_m'],rotation_rad=r['maximum_node_rotation_rad'],clearance_hits=r['clearance']['hits'],
            minimum_tension_N=min(r['state']['tensions']),maximum_tension_N=max(r['state']['tensions']))
        rows.append(row);print(row,flush=True)
    result=dict(scope=__doc__,cases=rows,hardware_qualified=False,source_hashes={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in set(files)})
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);x=p.parse_args();run(x.output)
