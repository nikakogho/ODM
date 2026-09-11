"""Retain a source-bound whole-trajectory comparison of two saved cases."""
import argparse,hashlib,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import stop_trajectory_checks as check,artifact_json


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--coarse',type=Path,required=True);p.add_argument('--fine',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh report required')
    paths=[a.coarse,a.fine,Path(__file__),Path(check.__file__),Path(artifact_json.__file__)]
    manifest={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    r=check.compare(json.loads(a.coarse.read_text())['trace'],json.loads(a.fine.read_text())['trace'])
    r['sources_unchanged']=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in manifest.items());r['passed']=r['passed'] and r['sources_unchanged'];r['source_manifest']=manifest
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(artifact_json.dumps(r));print(artifact_json.dumps(r));raise SystemExit(0 if r['passed'] else 1)
