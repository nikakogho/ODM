"""Two assumed trip latencies; physical brake response remains simulated."""
import argparse
import hashlib
import json
from pathlib import Path
import time
from scripts import n10_power_loss_probe as probe,compare_n10_power_loss as compare


def run(checkpoint,output):
    if output.exists():raise ValueError('Fresh output required')
    # Strict load before creating the output; no source waiver for the seed.
    probe.load(checkpoint)
    output.mkdir(parents=True);began=time.perf_counter();rows=[];pairs=[];failure=None
    def sources():return {**probe.service.sources(),**{str(Path(p)):hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in (__file__,probe.__file__,compare.__file__,compare.common.__file__)}}
    manifest=sources()
    for delay in (.02,.1):
        base=f'trip-{round(delay*1000)}ms'
        for suffix,tol in (('',1e-7),('-refined',1e-8)):
            name=base+suffix;print(dict(starting=name),flush=True)
            result=probe.run(checkpoint,output/name,case='inverter_loss',tolerance=tol,brake_trip_delay_s=delay)
            rows.append(dict(name=name,completed=result['completed'],elapsed_s=result['elapsed_s']))
            if not result['completed']:failure='Incomplete diagnostic '+name;break
        if failure:break
        comparison=compare.run(output/base/'summary.json',output/(base+'-refined')/'summary.json',output/(base+'-comparison'))
        pairs.append(dict(delay_s=delay,passed=comparison['passed']))
        if not comparison['passed']:failure='Failed numerical comparison '+base;break
    report=dict(passed=failure is None and len(pairs)==2 and manifest==sources(),failure=failure,cases=rows,pairs=pairs,source_manifest=manifest,sources_unchanged=manifest==sources(),checkpoint_sha256=hashlib.sha256(checkpoint.read_bytes()).hexdigest(),elapsed_s=time.perf_counter()-began,
        scope='20/100 ms assumed interlock delay sensitivity; not an implemented detector, settled-load stop or physical hardware response bound.')
    (output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
    print({k:v for k,v in report.items() if k!='source_manifest'},flush=True);return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('checkpoint',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();raise SystemExit(0 if run(a.checkpoint,a.output)['passed'] else 1)
