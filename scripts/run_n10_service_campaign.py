"""Source-frozen nominal pairs sharing only compiled code, never physical state."""
import argparse,json,hashlib,time
from pathlib import Path
from scripts import run_n10_service_compiled as driver,compare_n10_service as comparison

CASES=(('retrieve',-.1,1e-7),('retrieve-refined',-.1,1e-8),('descend',.1,1e-7),('descend-refined',.1,1e-8))


def sources():
    return {**driver.service.sources(),str(Path(driver.__file__)):hashlib.sha256(Path(driver.__file__).read_bytes()).hexdigest(),
        str(Path(comparison.__file__)):hashlib.sha256(Path(comparison.__file__).read_bytes()).hexdigest(),__file__:hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}


def run(output):
    if output.exists():raise ValueError('Fresh campaign output required')
    output.mkdir(parents=True);manifest=sources();began=time.perf_counter();rows=[];pairs=[]
    for name,travel,tolerance in CASES:
        print(dict(starting=name,travel_m=travel,tolerance=tolerance),flush=True)
        report=driver.run(output/name,travel=travel,tolerance=tolerance,budget=1200.)
        rows.append(dict(case=name,passed=report['passed'],verified=report['verified'],outcome=report['outcome'],elapsed_s=report['elapsed_s']))
        if not report['passed']:break
        if name.endswith('-refined'):
            base=name.removesuffix('-refined')
            result=comparison.run(output/base/'summary.json',output/name/'summary.json',output/(base+'-comparison'))
            pairs.append(dict(case=base,passed=result['passed']))
            if not result['passed']:break
    report=dict(passed=len(rows)==4 and len(pairs)==2 and all(r['passed'] for r in (*rows,*pairs)) and manifest==sources(),cases=rows,pairs=pairs,source_manifest=manifest,sources_unchanged=manifest==sources(),elapsed_s=time.perf_counter()-began,
        scope='Two nominal supported service directions, two temporal tolerances; compiled code reused but physical initial state rebuilt per case. Not N10 completion.')
    (output/'summary.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print({k:v for k,v in report.items() if k!='source_manifest'},flush=True);return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args();raise SystemExit(0 if run(args.output)['passed'] else 1)
