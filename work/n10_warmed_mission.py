"""Separate measured cold compilation from the unchanged physical interval budget."""
import argparse,hashlib,json,time
from dataclasses import asdict,replace
from pathlib import Path
import numpy as np
from work import n10_current_package_campaign as campaign


def run(parent,config,output,case,tolerance,*,maximum_step=.002,resume=None):
    if output.exists():raise ValueError('Fresh warmed campaign output required')
    f=campaign.mission;a=f.a;before=f.sources();start=time.perf_counter()
    if resume is None:
        c,m,base,state,_,_,memory,*_=f.launch.unpack(parent/'final-restart.json')
        mc=json.loads(config.read_bytes());mc['support_mode']='guided' if case=='supported' else 'free-after-transfer'
        env,fixed,control=f.join(c,m,base,state,memory,mc)
    else:c,m,base,state,memory,mc,control,env,fixed,*_=f.unpack(resume)
    original=a.restart.canonical(asdict(state))
    print(dict(phase='cold_compile_only',case=case),flush=True)
    for locks in (fixed,()):
        a.h.system(m,state.drive,env,locks)
        drive=replace(state.drive,mode='free',isolated=False)
        y,rhs,_=a.d.interval(m,drive,fixed=locks,environment=env,request=0.,clutch_capacity=0.,brake_capacity=0.,_event_probe=True)
        rate=rhs(y)
        if not np.all(np.isfinite(rate)):raise ValueError('Finite cold-compile diagnostic required')
    elapsed=time.perf_counter()-start
    if original!=a.restart.canonical(asdict(state)) or before!=f.sources():raise ValueError('Warmup must not advance state or change sources')
    if elapsed>240:raise RuntimeError('Cold compilation review budget 240 s exceeded')
    print(dict(phase='compiled_without_advancing_state',elapsed_s=elapsed),flush=True)
    result=campaign.run(parent,config,output,case,tolerance,maximum_step=maximum_step,resume=resume)
    row=dict(scope=__doc__,warmup_s=elapsed,physical_state_unchanged=True,
        script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),sources_unchanged=before==f.sources(),
        mission_passed=result['passed'],physical_interval_budget_s=120.)
    (output/'warmup.json').write_text(json.dumps(row,indent=2,allow_nan=False),encoding='utf-8')
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('parent',type=Path);p.add_argument('--config',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--case',choices=('supported','free'),required=True);p.add_argument('--tolerance',type=float,choices=(1e-7,1e-8),default=1e-7)
    p.add_argument('--maximum-step',type=float,choices=(.002,.001),default=.002);p.add_argument('--resume',type=Path);a=p.parse_args();raise SystemExit(0 if run(a.parent,a.config,a.output,a.case,a.tolerance,maximum_step=a.maximum_step,resume=a.resume)['passed'] else 1)
