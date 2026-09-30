"""Save the explicit provisional yaw/support inventory and its actual model."""
from pathlib import Path
from dataclasses import asdict
import argparse,hashlib
from scripts import n09_swivel_package as package,n04_model as a,artifact_json


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh owned package required')
    before=a.source_manifest();c,inventory=package.reference();m,e,s,report=a.build(c)
    result=dict(scope=__doc__,inventory=inventory,equipment_mass_kg=report['total_mass_kg']-c['person']['mass_kg'],model_report=report,
        yaw_mass_kg=m.mechanical.swivel_mass,moving_mass_kg=m.mechanical.carriage_mass,model=asdict(m),sources=before,sources_unchanged=before==a.source_manifest(),
        package_source_sha256=hashlib.sha256(Path(package.__file__).read_bytes()).hexdigest(),fresh_equilibrium_qualified=False,dynamic_qualification=False)
    args.output.mkdir();(args.output/'input.json').write_text(artifact_json.dumps(c),encoding='utf-8');(args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print({k:result[k] for k in ('equipment_mass_kg','yaw_mass_kg','moving_mass_kg','sources_unchanged')})


if __name__=='__main__':main()
