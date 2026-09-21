"""Source-bound catalogue screening with explicit wear/friction countercases."""
import argparse,hashlib,itertools,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import disc_caliper_screen as screen


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('spec','source_dir','output'):p.add_argument('--'+name.replace('_','-'),type=Path,required=True)
    a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    spec,doc=screen.parse(a.spec.read_bytes())
    files=[Path(__file__),Path(screen.__file__),a.spec,*sorted(a.source_dir.glob('*.pdf'))]
    hashes={str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
    available={hashes[str(f.resolve())] for f in files[3:]}
    if any(row['sha256'] not in available for row in doc['sources']):raise ValueError('Every declared original source PDF must match its content hash')
    cases=[]
    for inches,wear,mu in itertools.product((8.,10.),(0.,.06,.12),(.45,.30)):
        result=screen.assess(spec,disc_diameter_m=inches*.0254,total_pad_wear_m=wear*.0254,
            friction_coefficient=mu,required_torque_Nm=150.)
        cases.append(dict(disc_diameter_in=inches,total_pad_wear_in=wear,assumed_friction=mu,**result))
    report=dict(audit_completed=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in hashes.items()),
        cases=cases,nominal_cases_meeting_demand=sum(r['nominal_demand_met'] for r in cases),
        source_manifest=hashes,hardware_qualified=False,
        assumptions=dict(required_torque_Nm=150.,friction_sensitivity=[.45,.30],calipers_per_disc=1,
            interpolation='Piecewise linear between published total-wear nodes; unvalidated between-node and friction scaling assumptions.'),
        scope='Nominal static torque screening only. Failed wear/friction combinations retained. Source hash matching is integrity checking, not manufacturer application approval.')
    if not report['audit_completed']:raise RuntimeError('Source content changed during audit')
    a.output.mkdir(parents=True);(a.output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
    print(dict(audit_completed=report['audit_completed'],cases=len(cases),nominal_cases_meeting_demand=report['nominal_cases_meeting_demand'],hardware_qualified=False))
