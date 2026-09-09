"""Expected-failure campaign for the reduced continuous interface benchmark."""
from dataclasses import replace
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from simulation.scripts.run_r14_transfer_1d import run,m,manifest

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Refusing overwrite')
    before=manifest();base=m.Parameters(); rows=[]
    specs=[('no-launch',dict(launch_peak_force=0.),2.,False),
           ('insufficient-launch',dict(launch_peak_force=1.),2.,False),
           ('clutch-never-engages',dict(clutch_capacity_nm=0.),20.,False),
           ('high-payout-drag',dict(launch_tail_force=100.),2.,False),
           ('late-engagement',dict(engagement_delay=1.),20.,True),
           ('late-engagement-extended',dict(engagement_delay=1.),80.,True)]
    a.output.mkdir(parents=True)
    for name,change,duration,expected in specs:
        print(name,flush=True)
        result=run(replace(base,**change),duration)
        result.update(name=name,expected_transfer=expected,expectation_passed=result['transferred']==expected and result['numerical_gate'])
        (a.output/(name+'.json')).write_text(json.dumps(result,indent=2,allow_nan=False))
        rows.append({k:v for k,v in result.items() if k!='frames'})
    report=dict(rows=rows,source_manifest=before,sources_unchanged=before==manifest(),passed=all(r['expectation_passed'] for r in rows))
    (a.output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False));print(json.dumps(dict(passed=report['passed'],sources_unchanged=report['sources_unchanged'])))
    return 0 if report['passed'] and report['sources_unchanged'] else 1

if __name__=='__main__':raise SystemExit(main())
