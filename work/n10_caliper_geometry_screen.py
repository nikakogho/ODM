"""Catalogue-front-envelope correction and bounded housing placement screen.

Not CAD: the axial 110 mm envelope includes an explicit unverified allowance.
Disc-slot shape, mounts, hoses and piston geometry remain unresolved. An AABB
overlap is a review flag; no overlap is not a manufactured clearance claim.
"""
import argparse,copy,hashlib,json,math
from pathlib import Path
import numpy as np
from scripts import n03_package as package,artifact_json


def run(input_path,output):
    if output.exists():raise ValueError('Fresh geometry audit required')
    output.mkdir();raw=json.loads(input_path.read_bytes());doc=raw['input']['package'];drawing=Path('work/r31-light-caliper-source-v1/pfs47-drawing.pdf')
    before=package.audit(doc);sources={str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in (input_path,drawing,Path(__file__),Path(package.__file__),Path(package.mp.__file__))}
    width=5.060*.0254;height=5.352*.0254;radial_center_shift=(5.352-5.060)*.0254/2
    radius=doc['drum']['disc_diameter_m']/2-.870*.0254
    old=[dict(name=r['name'],dimensions_m=r['dimensions_m'],radial_distance_m=math.hypot(r['center_m'][0]-next(x['center_m'][0] for x in doc['components'] if x['name']==r['name'].split('_')[0]+'_disc'),r['center_m'][2]),required_braking_radius_m=radius) for r in doc['components'] if r['group']=='caliper']
    cases=[];candidates=[]
    for direction in (-1,1):
        for offset in (.025,.035,.045):
            for angle in (0.,math.pi/4,math.pi/2,3*math.pi/4):
                candidate=copy.deepcopy(doc)
                for side in ('left','right'):
                    disc=next(r for r in candidate['components'] if r['name']==side+'_disc');rows=[r for r in candidate['components'] if r['group']=='caliper' and r['name'].startswith(side+'_')]
                    for index,row in enumerate(rows):
                        theta=angle+index*math.pi;R=np.array([[math.cos(theta),0.,math.sin(theta)],[0.,1.,0.],[-math.sin(theta),0.,math.cos(theta)]])
                        radial=R@np.array([0.,0.,1.]);center=np.asarray(disc['center_m'])+(radius+radial_center_shift)*radial+np.array([0.,direction*offset,0.])
                        row.update(center_m=center.tolist(),dimensions_m=[width,.110,height],rotation=R.tolist(),dimensions_status='drawing-front-envelope; assumed axial bounding allowance; pad datum alignment needs CAD',source='PFS47 drawing SHA256 '+sources[str(drawing)])
                audit=package.audit(candidate)
                pairs=[p for p in audit['proxy_overlaps'] if any('caliper' in name for name in p)]
                # A caliper must surround its own disc. This exception is named
                # and not applied to another disc, shaft, frame or any housing.
                intended=lambda pair:any('caliper' in n for n in pair) and any(n.endswith('_disc') for n in pair) and pair[0].split('_')[0]==pair[1].split('_')[0]
                unwanted=[p for p in pairs if not intended(p)]
                row=dict(direction=direction,axial_offset_m=offset,angle_rad=angle,caliper_pairs=pairs,non_disc_overlap_flags=unwanted,count=len(unwanted),mass_change_kg=audit['total_installed_kg']-before['total_installed_kg'],envelope_m=audit['envelope_dimensions_m'])
                cases.append(row);candidates.append(candidate)
    best=min(range(len(cases)),key=lambda i:cases[i]['count'])
    result=dict(scope=__doc__,sources=sources,front_width_m=width,front_height_m=height,axial_envelope_assumed_m=.110,braking_radius_m=radius,old_calipers=old,cases=cases,best_index=best,best=cases[best],package_qualified=False,hardware_qualified=False,sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');(output/'candidate.json').write_text(artifact_json.dumps(candidates[best]),encoding='utf-8')
    print({k:v for k,v in result.items() if k not in ('sources','cases','old_calipers')})


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();run(a.input,a.output)
