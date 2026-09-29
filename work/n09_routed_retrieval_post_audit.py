"""Retain complete event/peak/history verdicts without changing old receipts."""
from pathlib import Path
import hashlib,json
from scripts import artifact_json,n09_retrieval_comparison as comparison

def main():
    root=Path('work/n09-routed-retrieval-campaign-v3')
    target=root/'post-audit.json'
    if target.exists():raise ValueError('Fresh receipt required')
    paths=[root/(name+'.json') for name in ('base16','time16','space32')]
    runs=[json.loads(p.read_text()) for p in paths]
    source_paths=[Path(__file__),Path(comparison.__file__),Path('work/n09_routed_retrieval_campaign.py')]
    hashes=lambda ps:{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in ps}
    before=hashes(paths+source_paths)
    result=dict(time16=comparison.assess(runs[0],runs[1]),space16_32=comparison.assess(runs[0],runs[2]),
        inputs_and_sources=before,physical_route_qualified=False,full_mission_qualified=False,
        disposition='Retain failed spatial guide-angle gate. Carry guide-phase qualification into the physical direct-exit route; do not silently waive it or relabel this mesh qualified.')
    result['files_unchanged']=before==hashes(paths+source_paths)
    target.write_text(artifact_json.dumps(result),encoding='utf-8')
    print({k:result[k]['passed'] for k in ('time16','space16_32')})

if __name__=='__main__':main()
