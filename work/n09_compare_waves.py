from pathlib import Path
import argparse,json,hashlib
from scripts import n09_wave_comparison as compare,artifact_json


def main():
    p=argparse.ArgumentParser();p.add_argument('base',type=Path);p.add_argument('fine',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh strict comparison required')
    a,b=[json.loads(x.read_text()) for x in (args.base,args.fine)];result=compare.assess(a,b)
    paths=[args.base,args.fine,Path(__file__),Path(compare.__file__),Path(compare.comparison.__file__),Path('work/n09_routed_retrieval_campaign.py')]
    result['inputs_and_analysis_sources']={str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in paths}
    args.output.mkdir();(args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(result['passed'],flush=True)


if __name__=='__main__':main()
