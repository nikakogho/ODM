"""Read-only output diagnostic after failed fine temporal ladder; never qualification."""
import hashlib,json,time
from pathlib import Path
from scripts import artifact_json
from work import n09_swivel_residual_qualified_mesh as campaign


def run():
    output=Path('work/n09-swivel-196-saved-diagnostic-v1')
    if output.exists():raise ValueError('Fresh diagnostic output required')
    output.mkdir();began=time.perf_counter();old=campaign.final.old
    parent=Path('work/n09-swivel-196-output-decision-v1');receipt=json.loads((parent/'summary.json').read_bytes())
    campaign.verify_sources(receipt)
    if receipt['passed'] or not receipt['sources_unchanged']:raise ValueError('Retain actual failed qualification')
    cm,ce,_,_=old.load(Path('work/n09-swivel-next-mesh-v3'),100)
    fm,fe,_,_=old.load(Path('work/n09-swivel-196-prolongated-v2'),196)
    files=[parent/'summary.json',Path('work/n09-swivel-tight-recovery-v1/100-1e-08.json'),parent/'196-1e-07.json']
    traces=[json.loads(p.read_bytes()) for p in files[1:]]
    result=dict(scope=__doc__,qualification_passed=False,parent_qualification_passed=False,
        engineering_diagnostic=old.spatial.compare(cm,ce,traces[0],fm,fe,traces[1],temporal=False),
        inputs={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
        sources={**receipt['sources'],str(Path(__file__)):hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},elapsed_s=time.perf_counter()-began)
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(result['engineering_diagnostic'],flush=True)


if __name__=='__main__':run()
