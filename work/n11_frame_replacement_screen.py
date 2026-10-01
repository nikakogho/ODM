"""Bounded in-place hollow-frame replacement screen, not structural acceptance.

Only four old frame bars are replaced. Exact wall inventory is used for mass
and box-overlap tests. Incident frame joints need miter/connection detailing.
Generous corner stiffness is an upper bound, never a supplied root spring.
"""
import argparse,copy,hashlib,json
from pathlib import Path
import numpy as np
from scripts import artifact_json,n11_tube_inventory as tubes
from work.n11_body_package_screen import separation


def members(c,width,wall):
    if not .02<=width<=.1 or not .001<=wall<width/2:raise ValueError('Bounded hollow frame dimensions required')
    bars={p['name']:p for p in c['package']['components'] if p['name'].startswith('frame_bar_')}
    xs=[bars['frame_bar_left']['center_m'][0],bars['frame_bar_right']['center_m'][0]]
    zs=[bars['frame_bar_back']['center_m'][2],bars['frame_bar_front']['center_m'][2]]
    y=bars['frame_bar_left']['center_m'][1];result=[]
    for side,x in zip(('left','right'),xs):result.append((side,[x,y,zs[0]],[x,y,zs[1]]))
    for face,z in zip(('back','front'),zs):result.append((face,[xs[0],y,z],[xs[1],y,z]))
    return [dict(name='frame_replacement_'+name,start_m=a,end_m=b,outer_width_m=width,wall_m=wall,
        mass_kg=float(np.linalg.norm(np.array(b)-a)*2700*(width**2-(width-2*wall)**2))) for name,a,b in result]


def generous_stiffness(member):
    w=member['outer_width_m'];t=member['wall_m'];I=(w**4-(w-2*t)**4)/12
    d=np.array(member['end_m'])-member['start_m'];L=np.linalg.norm(d);axis=d/L
    # Square section is isotropic in its bending plane. Polar J overestimates
    # the torsional stiffness and fixed far ends overestimate frame restraint.
    bend=4*69e9*I/L;twist=69e9/(2*1.33)*2*I/L
    return bend*np.eye(3)+(twist-bend)*np.outer(axis,axis)


def overlaps(parts,oldparts):
    hits=[]
    for p in parts:
        for old in oldparts:
            margin=separation(np.array(p['center_m']),np.array(p['rotation']),np.array(p['dimensions_m'])/2,
                np.array(old['center_m']),np.array(old['rotation']),np.array(old['dimensions_m'])/2)
            if margin < -1e-10:hits.append(dict(wall=p['name'],component=old['name'],separating_axis_margin_m=float(margin)))
    return hits


def run(source,output):
    if output.exists():raise ValueError('Fresh replacement-frame screen required')
    c=json.loads((source/'input.json').read_bytes());allparts=c['package']['components'];bars=[p for p in allparts if p['name'].startswith('frame_bar_')]
    # The existing outboard roots are deliberate connections, not clearance
    # evidence. All other inventory components, including guards, stay tested.
    others=[p for p in allparts if p not in bars and not p['name'].startswith(('mount_light_','light_')) and p['group']!='pneumatic_gas']
    baseline=overlaps(bars,others);baseline_names={h['component'] for h in baseline};rows=[]
    for w,t in ((.025,.002),(.04,.003),(.05,.003),(.06,.003),(.06,.004)):
        frame=members(c,w,t);parts=[p for m in frame for p in tubes.parts(m,allparts[0])];hits=overlaps(parts,others)
        byname={m['name'].removeprefix('frame_replacement_'):m for m in frame};corners=[]
        for side in ('left','right'):
            for face in ('front','back'):
                K=generous_stiffness(byname[side])+generous_stiffness(byname[face]);corners.append(dict(name=side+'_'+face,eigenvalues_Nm_rad=np.linalg.eigvalsh(K)))
        r=dict(width_m=w,wall_m=t,mass_kg=sum(p['mass_kg'] for p in parts),mass_change_kg=sum(p['mass_kg'] for p in parts)-sum(p['mass_kg'] for p in bars),
            generous_minimum_corner_stiffness_Nm_rad=min(min(x['eigenvalues_Nm_rad']) for x in corners),corners=corners,
            overlaps=hits,newly_intersected_components=sorted({h['component'] for h in hits}-baseline_names),
            existing_overlap_components=sorted({h['component'] for h in hits}&baseline_names),
            passes_necessary_1e5_stiffness_screen=min(min(x['eigenvalues_Nm_rad']) for x in corners)>=1e5,
            passes_nominal_material_overlap_screen=not hits,actual_root_load_path_qualified=False,
            frame_members=frame,material_inventory=parts)
        rows.append(r);print({k:r[k] for k in ('width_m','wall_m','mass_change_kg','generous_minimum_corner_stiffness_Nm_rad','newly_intersected_components','existing_overlap_components')},flush=True)
    result=dict(scope=__doc__,cases=rows,baseline_overlaps=baseline,any_structurally_qualified_candidate=False,
        assumptions=['E=69 GPa, nu=0.33, density=2700 kg/m3 are assumptions, not material certification',
            'Ideal untrimmed tube walls; joints require miter and connection redesign, not zero-mass ideal intersections',
            'Square-tube torsion uses polar upper bound, not a validated torsion constant',
            'Outboard support-to-frame joints omitted from overlap check and explicitly unresolved',
            'Other equipment is unchanged; overlaps are reported even when inherited from the old frame',
            'Passing the stiffness upper-bound screen is necessary only; a connected loaded frame FE model is still required'],
        source_hashes={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in (source/'input.json',Path(__file__),Path(tubes.__file__),Path('work/n11_body_package_screen.py'))})
    output.mkdir(parents=True);(output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);x=p.parse_args();run(x.source,x.output)
