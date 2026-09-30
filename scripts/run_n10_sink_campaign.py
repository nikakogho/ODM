"""Qualify healthy longer profile first, then declared battery/dump conditions."""
import argparse
import hashlib
import json
from pathlib import Path
import time
from scripts import run_n10_sink_service as service,compare_n10_sink_service as compare


def run(baseline,output):
    if output.exists():raise ValueError('Fresh campaign output required')
    raw=baseline.read_bytes();base=json.loads(raw)
    if base['condition']!='healthy' or base['tolerance']!=1e-7 or base['passed'] is not True or base['failure'] is not None or base['terminal'] is not None or not all(base['checks'].values()):
        raise ValueError('Completed passing healthy baseline required before sink faults')
    if base['source_manifest']!=service.sources():raise ValueError('Current baseline sources required')
    output.mkdir(parents=True);began=time.perf_counter();cases=[dict(name='healthy',input=str(baseline),elapsed_s=base['elapsed_s'])];pairs=[];failure=None
    def sources():return {**service.sources(),__file__:hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),compare.__file__:hashlib.sha256(Path(compare.__file__).read_bytes()).hexdigest(),compare.common.__file__:hashlib.sha256(Path(compare.common.__file__).read_bytes()).hexdigest()}
    before=sources()
    for condition in service.CONDITIONS:
        paths=[]
        for suffix,tol in (('',1e-7),('-refined',1e-8)):
            if condition=='healthy' and suffix=='':paths.append(baseline);continue
            name=condition+suffix;print(dict(starting=name),flush=True)
            result=service.run(output/name,condition=condition,tolerance=tol)
            paths.append(output/name/'summary.json')
            cases.append(dict(name=name,input=str(paths[-1]),elapsed_s=result['elapsed_s'],mission_passed=result['passed'],terminal=result['terminal']))
            if result['failure'] is not None or (result['terminal'] is None and not result['passed']):
                failure='Incomplete or failed mission: '+name;break
        if failure:break
        result=compare.run(*paths,output/(condition+'-comparison'));pairs.append(dict(condition=condition,passed=result['passed'],outcome=result['outcome']))
        if not result['passed']:failure='Numerical comparison failed: '+condition;break
    result=dict(passed=failure is None and len(pairs)==4 and before==sources(),failure=failure,cases=cases,pairs=pairs,
        elapsed_s=time.perf_counter()-began,baseline_sha256=hashlib.sha256(raw).hexdigest(),source_manifest=before,sources_unchanged=before==sources(),
        scope='Paired supported sink-service cases; agreement on terminal overvoltage is a counterexample, not a successful or hardware-safe mission.')
    (output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
    print({k:v for k,v in result.items() if k!='source_manifest'},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('baseline',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();raise SystemExit(0 if run(a.baseline,a.output)['passed'] else 1)
