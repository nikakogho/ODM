"""Validate explicit winding inputs and export both derived benchmark models."""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from simulation.src.odm_sim import r30_winding_inputs as inputs
from simulation.scripts.run_regression import manifest


def main():
    p=argparse.ArgumentParser();p.add_argument('--config',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if a.output.exists():p.error('Refusing overwrite')
    before=manifest();raw=a.config.read_bytes();document=inputs.parse(raw)
    transfer,drive,report=inputs.models(document)
    report.update(transfer_parameters=asdict(transfer),electrical_gear_parameters=asdict(drive),
                  input_file_sha256=hashlib.sha256(raw).hexdigest(),source_manifest=before,
                  sources_unchanged=before==manifest(),inputs_unchanged=raw==a.config.read_bytes())
    a.output.mkdir(parents=True);(a.output/'models.json').write_text(json.dumps(report,indent=2,allow_nan=False))
    print(json.dumps({k:v for k,v in report.items() if k not in ('transfer_parameters','electrical_gear_parameters','source_manifest')}))
    return 0 if report['sources_unchanged'] and report['inputs_unchanged'] else 1

if __name__=='__main__':raise SystemExit(main())
