"""Corrected direct-layout hold, complete-state fresh-process restart check."""
from pathlib import Path
import argparse,hashlib,json,subprocess,sys,time
import numpy as np
from scripts import n09_direct_checkpoint as checkpoint,artifact_json,n09_state_comparison
from work import n09_direct_hold as hold


def sources():
    paths=[Path(__file__).resolve(),Path(hold.__file__).resolve(),Path(n09_state_comparison.__file__).resolve()]
    return {**checkpoint.sources(),**{p.relative_to(checkpoint.a.restart.ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}


def main():
    p=argparse.ArgumentParser();p.add_argument('--worker',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh result required')
    if args.worker:
        r=hold.advance(args.worker.read_text(),.06)
        args.output.write_text(artifact_json.dumps(r),encoding='utf-8');return
    args.output.mkdir(parents=True);before=sources();began=time.perf_counter()
    receipt=Path('work/n09-direct-initial16-v4/summary.json');encoded=checkpoint.from_initial_receipt(json.loads(receipt.read_text()))
    (args.output/'initial.json').write_text(encoded,encoding='utf-8')
    whole=hold.advance(encoded,.1);(args.output/'whole.json').write_text(artifact_json.dumps(whole),encoding='utf-8')
    prefix=hold.advance(encoded,.04);(args.output/'prefix.json').write_text(artifact_json.dumps(prefix),encoding='utf-8')
    for r in (whole,prefix):
        if not all(r[k] for k in ('completed','energy_passed','hold_passed','sources_unchanged')):raise RuntimeError('Complete initial hold prerequisite failed')
    (args.output/'split.json').write_text(prefix['checkpoint'],encoding='utf-8')
    child=subprocess.run([sys.executable,'-m','work.n09_direct_restart_check','--worker',str(args.output/'split.json'),'--output',str(args.output/'suffix.json')],capture_output=True,text=True,timeout=360)
    (args.output/'worker.log').write_text(child.stdout+child.stderr,encoding='utf-8')
    if child.returncode:raise RuntimeError('Fresh-process direct hold continuation failed')
    suffix=json.loads((args.output/'suffix.json').read_text());x=whole['final_state'];y=suffix['final_state']
    differences={k:float(np.max(abs(np.asarray(x['drive'][k])-np.asarray(y['drive'][k])))) for k in ('q','v','circuit')}
    differences.update({k:abs(x['drive'][k]-y['drive'][k]) for k in ('time','brake_heat','clutch_heat','environment_heat')})
    differences['projection_work']=abs(x['projection_work']-y['projection_work'])
    discrete=n09_state_comparison.compare(x,y)['discrete_state_equal']
    result=dict(passed=discrete and max(differences.values())<=1e-8 and all(suffix[k] for k in ('completed','energy_passed','hold_passed','sources_unchanged')),
        differences=differences,discrete_state_equal=discrete,gate=1e-8,initial_receipt_sha256=hashlib.sha256(receipt.read_bytes()).hexdigest(),
        sources=before,sources_unchanged=before==sources(),wall_s=time.perf_counter()-began,
        scope='100 ms initial supported hold versus 40 ms plus fresh-process 60 ms. No travel/preload/fault restart or long-hold credit.')
    (args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print({k:v for k,v in result.items() if k!='sources'},flush=True)
    raise SystemExit(0 if result['passed'] and result['sources_unchanged'] else 1)

if __name__=='__main__':main()
