"""Join the screened member material to actual N04 mass/COM/inertia inputs.

Not a complete installed BOM: ideal untrimmed members are provisional and
their junction volumes/fasteners/eyes/guards remain unresolved. No trajectory,
free equilibrium or structural rating is inferred from constructing this model.
"""
from pathlib import Path
from dataclasses import asdict
import argparse,copy,hashlib,json
import numpy as np
from scripts import n04_model as a,n11_tube_inventory as tubes,artifact_json
from work import n11_layout_candidates as layout


def build(saved):
    if not saved['sources_unchanged'] or not saved['nonincident_capsule_screen_passed'] or saved['frame']['unintended_clearance_hits']:
        raise ValueError('Source-bound nominal geometry screen required')
    for name,digest in saved['sources'].items():
        if hashlib.sha256(Path(name).read_bytes()).hexdigest()!=digest:raise ValueError('Saved geometry source changed: '+name)
    c=copy.deepcopy(saved['input']);before=copy.deepcopy(c);frame=saved['frame'];oldnames={r['name'] for r in c['package']['components']}
    rows=[p for member in frame['members'] for p in tubes.parts(member,c['package']['components'][0])]
    if len({r['name'] for r in rows})!=len(rows) or oldnames.intersection(r['name'] for r in rows):raise ValueError('Unique new material owners required')
    c['package']['components'].extend(rows);c['provenance']['geometry']+='; screened offset frame member material owned explicitly, untrimmed joints and fittings unresolved'
    c['package']['limitations'].append('Mount member inventory is ideal untrimmed tube walls only; joint trims, connectors, eyes and guards unresolved')
    oldm,_,_,oldreport=a.build(before);m,env,state,report=a.build(c)
    delta=report['total_mass_kg']-oldreport['total_mass_kg'];expected=frame['added_member_mass_kg']
    if abs(delta-expected)>1e-10 or abs(m.mechanical.dry_mass-oldm.mechanical.dry_mass-expected)>1e-10:raise ValueError('New material must enter dry carrier exactly once')
    # Use the same unmodified route exit, without moving the body to rebalance
    # the additional frame mass or silently updating strap rest lengths.
    _,exit=layout.candidate(reverse=True,widen=frame['package_widen_m'],relocate=True,outboard=True,balance_body=True)
    screen=layout.inspect(c,exit)
    return c,dict(scope=__doc__,member_material_mass_kg=expected,additional_wall_components=len(rows),
        old_equipment_mass_kg=oldreport['total_mass_kg']-c['person']['mass_kg'],equipment_mass_kg=report['total_mass_kg']-c['person']['mass_kg'],
        total_person_and_equipment_kg=report['total_mass_kg'],model=asdict(m),model_report=report,gravity_load_line_screen=screen,
        unchanged_person_input=c['person']==before['person'],unchanged_strap_inputs=c['straps']==before['straps'],
        complete_inventory=False,fresh_equilibrium_qualified=False,dynamic_mount_qualified=False)


def main():
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh owned package required')
    old=json.loads(args.input.read_text());paths=[Path(tubes.__file__),Path(layout.__file__),Path(__file__)]
    def sources():return {**a.source_manifest(),**{str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in paths}}
    before=sources();c,r=build(old);r.update(sources=before,sources_unchanged=before==sources(),input_sha256=hashlib.sha256(args.input.read_bytes()).hexdigest())
    args.output.mkdir();(args.output/'input.json').write_text(artifact_json.dumps(c),encoding='utf-8');(args.output/'summary.json').write_text(artifact_json.dumps(r),encoding='utf-8')
    print({k:r[k] for k in ('member_material_mass_kg','additional_wall_components','equipment_mass_kg','total_person_and_equipment_kg','unchanged_person_input','unchanged_strap_inputs')},flush=True)
    print(r['gravity_load_line_screen'],flush=True)


if __name__=='__main__':main()
