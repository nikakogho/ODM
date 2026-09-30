"""Same N10 service sequence with the existing compiled mechanics backend.

Separate launcher preserves the already running source-frozen reference trace.
The wrapper is included in every source manifest; physics/control are unchanged.
"""
import argparse,hashlib
from pathlib import Path
from dataclasses import replace
from scripts import run_n10_service as service


def run(output,**kwargs):
    original_fixture=service.fixture;original_sources=service.sources
    def fixture(**kwargs):
        m,env,state,fixed,wear=original_fixture(**kwargs)
        return replace(m,numerical_backend='compiled'),env,state,fixed,wear
    def sources():return {**original_sources(),__file__:hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    service.fixture=fixture;service.sources=sources
    try:return service.run(output,**kwargs)
    finally:service.fixture=original_fixture;service.sources=original_sources


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--travel',type=float,choices=(-.1,.1),default=-.1);p.add_argument('--tolerance',type=float,choices=(1e-7,1e-8),default=1e-7);p.add_argument('--scenario',choices=service.SCENARIOS,default='nominal');args=p.parse_args()
    report=run(args.output,travel=args.travel,tolerance=args.tolerance,scenario=args.scenario)
    raise SystemExit(0 if report['verified'] else 1)
