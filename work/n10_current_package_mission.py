"""Current-inventory reduced mission inputs, retaining declared model omissions.

Reuses N06/N07 equations rather than creating another mission solver. Every
inventoried mass remains owned. Sealed carried air, an equivalent fairlead and
ideal prescribed brake/clutch action are diagnostic reductions, never the
qualified physical pneumatic mission. The input contains the original package.
"""
import argparse,copy,hashlib,json,math
from pathlib import Path
from scripts import n04_model as a,n06_launch as launch,n07_mission as mission,artifact_json
from work import n10_whole_package_decision as decision


def prepare(doc,geometry):
    c=launch.reference();n=c['input'];n['package']=copy.deepcopy(doc)
    n['person']=copy.deepcopy(geometry['person']);n['straps']=copy.deepcopy(geometry['straps'])
    outlet=list(geometry['rolling_guide']['center_assembly_m'])
    n['outlet_assembly_m']=outlet
    # Known input and output clutch rotor inertias belong to different shafts.
    change=next(x for x in doc['disconnect_inventory']['changes'] if x['side']=='left')
    n['rotors']['gear_and_limiter_J_kg_m2']+=change['input_inertia_kg_m2']
    n['rotors']['output_interface_J_kg_m2']+=change['output_inertia_kg_m2']
    n['electrical']['gear']['output_inertia']=n['rotors']['gear_and_limiter_J_kg_m2']
    n['electrical']['transfer']['drive_output_referred_inertia']=n['rotors']['gear_and_limiter_J_kg_m2']
    n['inventory_reduction']=dict(schema='n04-sealed-reduction-v1',package_digest=a.restart.digest(a.package.derived(doc)),
        gas_mode='sealed-initial-mass',route_mode='equivalent-one-cell',claim='diagnostic-not-full-mission-qualification')
    n['provenance']['runtime']+='; current complete listed inventory with explicit sealed-gas/equivalent-route reduction; not complete manufactured BOM'
    c['launch']['rear_assembly_m']=[outlet[0],outlet[1]+.06,outlet[2]]
    c['receiver']['center_m']=[outlet[0],outlet[1]+8.46,outlet[2]]
    c['support']='Current 66.743 kg listed inventory plus 120 kg person. Explicit fixed launch bench; transverse/attitude guides remain for supported N07. No free-body claim.'
    c['payout']['drag_N']=2.
    m,env,state,_,info=launch.initial(c)
    if abs(info['total_mass_kg']-(decision.package.audit(doc)['total_installed_kg']+120.))>1e-10:raise ValueError('Every current package mass must remain')
    maxradius=info['continuous_maximum_radius_m'];actual=doc['drum']['core_radius_m']+doc['drum']['barrel_wall_m']+doc['drum']['rope_diameter_m']/2
    contract=dict(scope=__doc__,model_report=info,source_package_digest=a.restart.digest(doc),
        original_geometry_digest=a.restart.digest(geometry),
        equivalent_annulus_vs_single_layer_radius=dict(single_layer_m=actual,annulus_max_m=maxradius,relative_difference=maxradius/actual-1),
        preserved=['all listed mass and positions','person mass and existing strap pickups/rest lengths','known input/output clutch axial inertia','same cable store for all reduced phases'],
        omitted=['finite air flow and spatial momentum','finite tooth engagement and coil energy','internal curved cable/guide route and moving traverse reaction','finite service-brake actuation','real launcher sizing','human contact/fit'],
        admission='best-case diagnostic only; no whole-device qualification from a pass',
        limits=dict(energy_J=.01,current_A=100.,person_mass_kg=120.))
    return c,mission.reference(),contract


def run(output,package_path=decision.PACKAGE):
    if output.exists():raise ValueError('Fresh mission-input output required')
    paths=(package_path,decision.GEOMETRY,Path(__file__),Path(decision.__file__))
    sources={**launch.sources(),**{str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}
    doc=json.loads(package_path.read_bytes());geometry=json.loads(decision.GEOMETRY.read_bytes())
    c,mc,contract=prepare(doc,geometry);contract['source_manifest']=sources
    contract['sources_unchanged']=all(hashlib.sha256((Path(k) if Path(k).is_absolute() else a.restart.ROOT/k).read_bytes()).hexdigest()==v for k,v in sources.items())
    output.mkdir(parents=True)
    for name,value in (('launch-config',c),('mission-config',mc),('contract',contract)):
        (output/(name+'.json')).write_text(artifact_json.dumps(value),encoding='utf-8')
    print(dict(total_mass_kg=contract['model_report']['total_mass_kg'],radius_comparison=contract['equivalent_annulus_vs_single_layer_radius'],sources_unchanged=contract['sources_unchanged']))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--package',type=Path,default=decision.PACKAGE);x=p.parse_args();run(x.output,x.package)
