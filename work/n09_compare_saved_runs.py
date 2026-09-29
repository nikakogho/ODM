"""Strict source/config/finite-value post-audit of two complete saved runs."""
from pathlib import Path
import argparse,hashlib,json
from scripts import artifact_json,n09_retrieval_comparison as compare

def main():
    p=argparse.ArgumentParser();p.add_argument('--baseline',type=Path,required=True);p.add_argument('--refined',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh post-audit required')
    paths=[args.baseline,args.refined,Path(__file__),Path(compare.__file__),Path('work/n09_routed_retrieval_campaign.py')]
    hashes=lambda:{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths};before=hashes()
    r=compare.assess(json.loads(args.baseline.read_text()),json.loads(args.refined.read_text()));r.update(inputs_and_sources=before,files_unchanged=before==hashes())
    args.output.mkdir(parents=True);(args.output/'summary.json').write_text(artifact_json.dumps(r),encoding='utf-8');print(dict(passed=r['passed'],files_unchanged=r['files_unchanged']))

if __name__=='__main__':main()
