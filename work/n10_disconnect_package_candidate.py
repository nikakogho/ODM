"""Explicit two-clutch envelope candidate on the revised air inventory.

Retains old support allowances as additional, unresolved support parts.
Moves both upstream stacks only as a geometry proposal, not a new qualified
shaft/frame/harness load path. No old motion trace is reused as qualification.
"""
import argparse,copy,hashlib,json
from pathlib import Path
import numpy as np
from scripts import n03_package as package,artifact_json
from work import n09_swivel_geometry as geometry


def build(original,comparator,clearance=.003,*,past_belt=False):
    package.audit(original)
    if type(clearance) not in (int,float) or not np.isfinite(clearance) or clearance<.001:raise ValueError('Explicit positive assembly clearance required')
    if 'disconnect_inventory' in original:raise ValueError('Cannot install the clutch twice')
    if type(past_belt) is not bool:raise ValueError('Explicit relocation choice required')
    part=comparator['candidates'][0];dim=comparator['drawing_dimensions_mm']
    if part['name']!='Ogura MZ16D' or part['mass_kg']<=0:raise ValueError('Explicit screened comparator required')
    doc=copy.deepcopy(original);rows=doc['components'];get=lambda name:next(r for r in rows if r['name']==name)
    axial=.001*sum(dim[k] for k in ('P','L','Q'));radial=max(dim['A']*.001,2*dim['E']*.001)
    changes=[]
    for side in ('left','right'):
        drum=get(side+'_drum');old=get(side+'_hub_bearings_disconnect');upstream=[get(side+'_'+name) for name in ('limiter','gear','motor')]
        for r in (drum,old,*upstream):
            if not np.array_equal(r['rotation'],np.eye(3)) or not np.array_equal(np.array(r['center_m'])[[0,2]],np.array(drum['center_m'])[[0,2]]):raise ValueError('This candidate requires the axis-aligned coaxial stack')
        old['name']=side+'_interface_support_allowance';old['group']='interface_support'
        old['source']='Retained previous 0.75 kg support/hub/bearing allocation; not a designed or bounded complete mount'
        old['center_m'][1]=drum['center_m'][1]+drum['dimensions_m'][1]/2+clearance+old['dimensions_m'][1]/2
        lower=old['center_m'][1]+old['dimensions_m'][1]/2+clearance
        bridge=0.
        if past_belt:
            guard=get(side+'_traverse_belt_guard')
            top=guard['center_m'][1]+np.abs(np.asarray(guard['rotation'])[1])@(np.asarray(guard['dimensions_m'])/2)
            bridge=max(0.,top+clearance-lower);lower+=bridge
        clutch=copy.deepcopy(old);clutch.update(name=side+'_hub_bearings_disconnect',group='interfaces',mass_kg=part['mass_kg'],dimensions_m=[radial,axial,radial],center_m=[drum['center_m'][0],lower+axial/2,drum['center_m'][2]],mass_basis='published_comparator',source=part['source'],dimensions_status='Conservative axial body plus all-orientation torque-arm box; no added shaft/adapter/fitting clearance',shape='uniform_box_proxy')
        rows.append(clutch)
        required=lower+axial+clearance
        shift=max(0.,required-(upstream[0]['center_m'][1]-upstream[0]['dimensions_m'][1]/2))
        for row in upstream:row['center_m'][1]+=shift
        changes.append(dict(side=side,upstream_shift_m=shift,unresolved_additional_bridge_span_m=bridge,clutch_name=clutch['name'],support_name=old['name'],input_inertia_kg_m2=part['rotor_J_kg_m2'],output_inertia_kg_m2=part['armature_J_kg_m2']))
    doc['disconnect_inventory']=dict(schema='n10-tooth-clutch-layout-proposal-v1',changes=changes,
        coil_total_W=2*part['coil_W'],use='Static inventory/clearance proposal only; moving shaft load paths and finite tooth actuation not joined',
        constraints=['Separate torque limiter retained','No friction synchronization attributed to tooth clutch','Loaded switching time remains unverified','Support allowances are not complete designed mounts','Modified frame/guards/harness clearances must be regenerated'])
    audit=package.audit(doc);expected=package.audit(original)['total_installed_kg']+2*part['mass_kg']
    if abs(audit['total_installed_kg']-expected)>1e-10:raise ValueError('Exactly-once clutch mass addition required')
    changed={side+'_'+name for side in ('left','right') for name in ('hub_bearings_disconnect','interface_support_allowance','limiter','gear','motor')}
    hits=[pair for pair in audit['proxy_overlaps'] if any(name in changed for name in pair) and not any('initial_gas' in name for name in pair)]
    box=lambda r:dict(center=r['center_m'],rotation=r['rotation'],half=np.asarray(r['dimensions_m'])/2)
    named={r['name']:r for r in rows};oriented=[pair for pair in hits if geometry.overlap(box(named[pair[0]]),box(named[pair[1]]))]
    return doc,dict(total_installed_kg=audit['total_installed_kg'],added_kg=2*part['mass_kg'],envelope_m=audit['envelope_dimensions_m'],changed_part_proxy_overlaps=hits,changed_part_oriented_box_overlaps=oriented,past_belt=past_belt,changes=changes,hardware_qualified=False,complete_BOM=False,price_known=False)


def run(output,past_belt=False):
    if output.exists():raise ValueError('Fresh output required')
    parent=Path('work/n10-air-package-screen-v2/candidate.json');source=Path('simulation/configs/n10-ogura-disconnect-comparator.json')
    doc,result=build(json.loads(parent.read_bytes()),json.loads(source.read_bytes()),past_belt=past_belt)
    result['sources']={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (parent,source,Path(__file__),Path(package.__file__),Path(package.mp.__file__),Path(geometry.__file__))}
    output.mkdir(parents=True)
    (output/'candidate.json').write_text(artifact_json.dumps(doc),encoding='utf-8');(output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(result,flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);parser.add_argument('--past-belt',action='store_true');args=parser.parse_args();run(args.output,args.past_belt)
