"""Small declared-section comparison, not optimization or material qualification."""
import argparse,hashlib,json
from pathlib import Path
from scripts import artifact_json
from work import n11_light_suspension as design,n11_light_tangent_balance as tangent,n11_light_arm_beam as beam


def run(output):
    if output.exists():raise ValueError('Fresh section comparison required')
    paths=(Path(__file__),Path(design.__file__),Path(tangent.__file__),Path(tangent.route.__file__),Path(beam.__file__),tangent.route.DETAIL)
    def manifest():return {**design.manifest(),**{str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}
    before=manifest();output.mkdir(parents=True);rows=[]
    for name,width,wall in [('25x2',.025,.002),('40x3',.040,.003),('50x3',.050,.003),('50x4',.050,.004)]:
        c,r=design.build(.5,(.08,0.,-.1),eye_y=-.15,crossed=True,stagger=.1,width=width,wall=wall)
        c,s=tangent.solve(c,json.loads(tangent.route.DETAIL.read_bytes()));b=beam.assess(c,s,r) if s['passed'] else None
        minimum_margin=min(q['margin_m'] for q in s['body_margins'])
        retained_geometry=r['checks']['nominal_body_margin'] and r['checks']['path_clearance']
        # This compares a member-only bound to a rigid package margin. It is
        # not a coupled deformed-clearance proof, and supplies no stress rating.
        screen=b is not None and b['calculation_passed'] and retained_geometry and b['maxima']['3.0']['maximum_displacement_m']<minimum_margin
        row=dict(name=name,width_m=width,wall_m=wall,added_mass_kg=r['added_mass_kg'],equipment_mass_kg=r['equipment_mass_kg'],
            nominal_static_passed=s['passed'],retained_geometry_clear=retained_geometry,member_calculation_passed=None if b is None else b['calculation_passed'],
            minimum_body_projection_margin_m=minimum_margin,member_only_deflection_below_nominal_margin=screen,
            beam_maxima=None if b is None else b['maxima'],static_checks=s['checks'],full_design_qualified=False)
        dest=output/name;dest.mkdir()
        for filename,value in [('input',c),('summary',s),('design',r),('beam',b)]:
            (dest/(filename+'.json')).write_text(artifact_json.dumps(value),encoding='utf-8')
        rows.append(row);print(row,flush=True)
    after=manifest()
    if after!=before:raise RuntimeError('Section comparison sources changed')
    candidates=[r for r in rows if r['member_only_deflection_below_nominal_margin']]
    result=dict(scope=__doc__,rows=rows,diagnostic_reference=min(candidates,key=lambda r:r['added_mass_kg'])['name'] if candidates else None,
        source_manifest=before,sources_unchanged=True,hardware_qualified=False,full_design_qualified=False,
        next_gate='Coupled arm deflection, strap loads and actual root joint/old-frame stiffness; no long rigid-frame mission admission',
        no_material_strength_gate='No alloy, temper, joint or fatigue allowable is established; reported stresses are demands only')
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);x=p.parse_args();run(x.output)
