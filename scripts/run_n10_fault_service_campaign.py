"""Guard fault pairs in the same physical runtime; no fake nominal pass."""
import argparse,json,hashlib,time
from pathlib import Path
from scripts import run_n10_service_compiled as driver,compare_n10_fault_service as comparison


def sources():
    return {**driver.service.sources(),**{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in map(Path,(__file__,driver.__file__,comparison.__file__,comparison.nominal.__file__))}}


def run(output):
    if output.exists():raise ValueError('Fresh campaign output required')
    output.mkdir(parents=True);manifest=sources();began=time.perf_counter();rows=[];pairs=[]
    for scenario in ('no_release','slow_release','blocked_exhaust'):
        valid=True
        for suffix,tolerance in (('',1e-7),('-refined',1e-8)):
            name=scenario+suffix;print(dict(starting=name),flush=True)
            report=driver.run(output/name,scenario=scenario,tolerance=tolerance,budget=1200.)
            rows.append(dict(case=name,verified=report['verified'],nominal_passed=report['passed'],outcome=report['outcome'],elapsed_s=report['elapsed_s']))
            if not report['verified'] or report['passed']:valid=False;break
        if not valid:break
        result=comparison.run(output/scenario/'summary.json',output/(scenario+'-refined')/'summary.json',output/(scenario+'-comparison'))
        pairs.append(dict(scenario=scenario,passed=result['passed']))
        if not result['passed']:break
    report=dict(passed=len(rows)==6 and len(pairs)==3 and all(r['passed'] for r in pairs) and manifest==sources(),cases=rows,pairs=pairs,source_manifest=manifest,sources_unchanged=manifest==sources(),elapsed_s=time.perf_counter()-began,
        scope='Three declared actuator-fault response pairs, not nominal mission success, exhaustive fault coverage or hardware safety.')
    (output/'summary.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print({k:v for k,v in report.items() if k!='source_manifest'},flush=True);return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args();raise SystemExit(0 if run(args.output)['passed'] else 1)
