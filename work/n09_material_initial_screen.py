"""Fresh actual-route equilibrium under a declared public-class EA input.

Not rope certification, dynamic sensitivity or assembly calibration.
"""
from pathlib import Path
from dataclasses import asdict
import argparse,time,hashlib
from scripts import n09_direct_initial as initial,artifact_json


def main():
    p=argparse.ArgumentParser();p.add_argument('--ea',type=float,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh screen required')
    args.output.mkdir();before=initial.sources();began=time.perf_counter()
    try:
        c,m,e,s,fixed,report=initial.fixture(16,free_cells=8,ea_N=args.ea)
        result=dict(completed=True,input=c,model=asdict(m),environment=asdict(e),state=asdict(s),fixed=fixed,report=report)
    except Exception as error:result=dict(completed=False,failure=repr(error))
    result.update(sources=before,sources_unchanged=before==initial.sources(),wall_s=time.perf_counter()-began,scope=__doc__,instrumentation_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print({k:v for k,v in result.items() if k not in ('sources','input','model','environment','state')},flush=True)


if __name__=='__main__':main()
