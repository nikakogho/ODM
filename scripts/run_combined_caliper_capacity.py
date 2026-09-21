"""Fresh necessary-condition grid; no design selection or hidden mass omission."""
import argparse,hashlib,itertools,json,math,sys,collections
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import combined_caliper_capacity as screen


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--spec',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    spec,_=screen.brake.parse(a.spec.read_bytes())
    files=[Path(__file__),Path(screen.__file__),Path(screen.brake.__file__),Path(screen.drive.__file__),a.spec]
    hashes={str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files};cases=[]
    for (name,kg,torque),count,inches,wear,mu,other,acc,radius in itertools.product(
        (('PLF80-90',4.5,142.),('PLF120',8.8,280.)),(1,2),(8.,10.),(0.,.06,.12),(.3,.45),(8.,12.,16.),(0.,1.),(.055,.07)):
        diameter=inches*.0254;disc_mass=math.pi*(diameter/2)**2*(.156*.0254)*7850.
        params=screen.drive.Inputs(other_kit_kg=other,gearbox_kg=kg,gearbox_duty_torque_Nm=torque,
            upward_acceleration_m_s2=acc,drum_radius_m=radius,limiter_fractional_tolerance=.1)
        result=screen.assess(params,spec,disc_diameter_m=diameter,disc_mass_kg=disc_mass,calipers_per_disc=count,
            total_pad_wear_m=wear*.0254,friction_coefficient=mu,brake_demand_multiplier=1.25)
        cases.append(dict(candidate=name,calipers_per_disc=count,disc_diameter_in=inches,total_pad_wear_in=wear,
            assumed_friction=mu,residual_other_kit_kg=other,upward_acceleration_m_s2=acc,drum_radius_m=radius,**result))
    keys=('candidate','calipers_per_disc','disc_diameter_in','residual_other_kit_kg','upward_acceleration_m_s2','drum_radius_m')
    groups=collections.defaultdict(list)
    for row in cases:groups[tuple(row[k] for k in keys)].append(row)
    envelopes=[]
    for config,rows in groups.items():
        if len(rows)!=6 or len({(r['total_pad_wear_in'],r['assumed_friction']) for r in rows})!=6:raise ValueError('Complete distinct six-case uncertainty grid required')
        if all(r['necessary_conditions_pass'] for r in rows):
            envelopes.append(dict(zip(keys,config),carried_mass_kg=rows[0]['drive']['carried_mass_kg'],
                minimum_nominal_brake_ratio=min(r['brake']['nominal_ratio'] for r in rows)))
    report=dict(audit_completed=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in hashes.items()),
        cases=len(cases),necessary_condition_passes=sum(r['necessary_conditions_pass'] for r in cases),
        hardware_ready_count=0,all_six_sampled_wear_friction_cases_pass=envelopes,
        rejections={k:sum(not r['checks'][k] for r in cases) for k in cases[0]['checks']},
        source_manifest=hashes,assumptions=dict(person_kg=120.,supported_lines=1,installed_drives=2,
            disc_density_kg_m3=7850.,disc_thickness_in=.156,disc_model='Unperforated solid disc; hubs and release system belong in explicitly assumed residual kit.',
            demand_multiplier=1.25,demand_multiplier_status='Assumed screening margin, not a certified safety factor.'),
        scope='Static/constant-acceleration force screen using existing gearbox/current/limiter bounds plus catalogue caliper wear and assumed friction. Not a final BOM, speed/heat/shock/contact/capture simulation or physical qualification.')
    if not report['audit_completed']:raise RuntimeError('Sources changed')
    a.output.mkdir(parents=True)
    for name,value in (('summary.json',report),('cases.json',cases)):(a.output/name).write_text(json.dumps(value,indent=2,allow_nan=False),encoding='utf-8')
    print({k:v for k,v in report.items() if k not in ('source_manifest','assumptions','scope')})
