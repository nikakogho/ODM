"""Initial robustness screens then paired admissible service variants."""
import argparse
import hashlib
import json
from pathlib import Path
import time
from scripts import run_n10_conditioned_service as service,compare_n10_conditioned_service as comparison


ORDER=('worn_6mm','loss_uncompensated','hot_half_capacity','loss_double_estimate')


def sources():
    return {**service.service.sources(),**{str(Path(p)):hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in (__file__,service.__file__,comparison.__file__,comparison.common.__file__,comparison.common.common.__file__)}}


def run(output):
    if output.exists():raise ValueError('Fresh campaign output required')
    output.mkdir(parents=True);before=sources();began=time.perf_counter();screens=[];cases=[];pairs=[];failure=None
    for variant in service.VARIANTS:
        report=service.run(output/'initial'/variant,variant=variant,initial_only=True)
        screens.append(dict(variant=variant,**report['initial_check']))
    for variant in ORDER:
        for suffix,tolerance in (('',1e-7),('-refined',1e-8)):
            name=variant+suffix;print(dict(starting=name),flush=True)
            report=service.run(output/name,variant=variant,tolerance=tolerance)
            cases.append(dict(name=name,passed=report['passed'],mission_run=report['mission_run'],elapsed_s=report.get('elapsed_s')))
            if not report['passed']:failure='Failed or incomplete variant: '+name;break
        if failure:break
        compared=comparison.run(output/variant/'summary.json',output/(variant+'-refined')/'summary.json',output/(variant+'-comparison'))
        pairs.append(dict(variant=variant,passed=compared['passed']))
        if not compared['passed']:failure='Temporal comparison failed: '+variant;break
    result=dict(passed=failure is None and len(pairs)==4 and before==sources(),failure=failure,
        initial_screens=screens,cases=cases,pairs=pairs,elapsed_s=time.perf_counter()-began,source_manifest=before,sources_unchanged=before==sources(),
        scope='Four admissible initial-condition/controller-error service pairs; two failed initial holds are retained. Not repeated duty, measured fade or complete N10 qualification.')
    (output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8');print({k:v for k,v in result.items() if k!='source_manifest'},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();raise SystemExit(0 if run(a.output)['passed'] else 1)
