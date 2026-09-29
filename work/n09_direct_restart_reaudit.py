"""Re-audit retained numerical results; no new trajectory or erased failure."""
from pathlib import Path
import hashlib,json
from scripts import n09_direct_checkpoint as checkpoint,n09_state_comparison as comparison,artifact_json

def main():
    root=Path('work/n09-direct-restart-v1');out=Path('work/n09-direct-restart-reaudit-v1')
    if out.exists():raise ValueError('Fresh re-audit required')
    paths=[root/(s+'.json') for s in ('whole','prefix','suffix')]
    paths += [Path(__file__),Path(comparison.__file__),Path('scripts/test_n09_state_comparison.py')]
    hashes=lambda:{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths};before=hashes()
    rows=[json.loads(p.read_text()) for p in paths[:3]]
    for r in rows:
        if not all(r[k] for k in ('completed','energy_passed','hold_passed','sources_unchanged')):raise ValueError('Complete unchanged hold leg required')
        if r['sources']!=checkpoint.sources():raise ValueError('Physical sources changed since hold')
        checkpoint.unpack(r['checkpoint'])
    result=comparison.compare(rows[0]['final_state'],rows[2]['final_state'])
    result.update(inputs_and_sources=before,files_unchanged=before==hashes(),scope='Postprocess correction: native tuples versus decoded JSON lists caused false discrete-state failure. Original failed report retained; same complete 100 ms and fresh-process split trajectories, no new dynamics.')
    out.mkdir();(out/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print({k:v for k,v in result.items() if k!='inputs_and_sources'})

if __name__=='__main__':main()
