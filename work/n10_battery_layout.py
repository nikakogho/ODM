"""Bounded battery relocation preserving person, straps, other masses and geometry.

Only the battery moves. No collision-free manufactured fit, wiring/mount
completion, dynamic clearance or price is inferred from the box screen.
"""
import argparse,copy,hashlib,itertools,json
from pathlib import Path
import numpy as np
from scripts import artifact_json,n03_package as package
from work import n10_whole_package_decision as decision
from work.n11_body_package_screen import separation


def screen(doc,human,center,clearance=.01):
    battery=next(x for x in doc['components'] if x['name']=='battery');R=np.array(battery['rotation']);half=np.array(battery['dimensions_m'])/2
    checks=[('person',np.array(human['center_assembly_m']),np.eye(3),np.array(human['dimensions_m'])/2)]
    checks.extend((r['name'],np.array(r['center_m']),np.array(r['rotation']),np.array(r['dimensions_m'])/2) for r in doc['components'] if r['name']!='battery' and r['group']!='pneumatic_gas')
    margins={name:separation(np.array(center),R,half,C,Q,h) for name,C,Q,h in checks}
    return dict(center_m=list(center),minimum_projection_clearance_m=min(margins.values()),
        failed_pairs={name:value for name,value in margins.items() if value<clearance},passed=min(margins.values())>=clearance)


def candidate(doc,human):
    original=copy.deepcopy(doc);battery=next(x for x in original['components'] if x['name']=='battery');origin=np.array(battery['center_m'])
    rows=[screen(doc,human,point) for point in itertools.product((-.10,0.,.10),(-.20,0.,.20,.30,.40,.50,.60),(-.20,0.,.10,.20,.35,.50))]
    allowed=[r for r in rows if r['passed']]
    if not allowed:raise ValueError('No screened relocation; retain failure')
    chosen=min(allowed,key=lambda r:(np.linalg.norm(np.array(r['center_m'])-origin),-r['minimum_projection_clearance_m']))
    battery['center_m']=chosen['center_m'];battery['source']+='; battery-only initial-box relocation, unchanged allocated mass; mount/wire route not qualified'
    before=package.audit(doc);after=package.audit(original)
    if abs(before['total_installed_kg']-after['total_installed_kg'])>1e-12:raise ValueError('Relocation must not erase mass')
    for old,new in zip(doc['components'],original['components']):
        if old['name']!='battery' and old!=new:raise ValueError('Unrequested component changed')
    return original,dict(scope=__doc__,old=screen(doc,human,origin),chosen=chosen,candidates=len(rows),survivors=len(allowed),
        all_candidates=rows,translation_m=(np.array(chosen['center_m'])-origin).tolist(),equipment_mass_kg=after['total_installed_kg'],
        changed_component='battery',person_or_straps_changed=False,complete_package=False,hardware_qualified=False)


def run(output):
    if output.exists():raise ValueError('Fresh battery-layout output required')
    paths=(decision.PACKAGE,decision.GEOMETRY,Path(__file__),Path(package.__file__),Path('work/n11_body_package_screen.py'))
    sources={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    doc=json.loads(decision.PACKAGE.read_bytes());human=json.loads(decision.GEOMETRY.read_bytes())['person']
    changed,result=candidate(doc,human);result.update(source_manifest=sources,sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in sources.items()))
    output.mkdir(parents=True)
    for name,value in (('candidate',changed),('summary',result)):(output/(name+'.json')).write_text(artifact_json.dumps(value),encoding='utf-8')
    print({k:v for k,v in result.items() if k not in ('all_candidates','source_manifest')},flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);run(p.parse_args().output)
