"""Require identical explicit robustness/controller inputs before comparison."""
import argparse
import json
from pathlib import Path
from scripts import compare_n10_sink_service as common


def run(normal,refined,output):
    a,b=[json.loads(p.read_bytes()) for p in (normal,refined)]
    if any(d.get('mission_run') is not True or not d.get('variant') or not d.get('initial_check',{}).get('admissible_initial_brake_hold') for d in (a,b)):
        raise ValueError('Two actual conditioned missions required')
    for key in ('variant','initial_check'):
        if a[key]!=b[key]:raise ValueError('Identical robustness and controller parameters required')
    return common.run(normal,refined,output)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('normal',type=Path);p.add_argument('refined',type=Path);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();raise SystemExit(0 if run(a.normal,a.refined,a.output)['passed'] else 1)
