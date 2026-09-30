"""Audit optimization agreement on the entire retained uniform-method prefix.

This does not change the original incomplete run or qualify its missing suffix.
Only unchanged physical equations and identical complete initial states may
be compared across explicitly different numerical error allocations.
"""
from pathlib import Path
import argparse,json,hashlib
from scripts import n04_model as a,n09_retrieval_comparison as frame,artifact_json
from work.n09_routed_retrieval_campaign import compare


def main():
    p=argparse.ArgumentParser();p.add_argument('original',type=Path);p.add_argument('candidate',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh prefix diagnostic required')
    A,B=[json.loads(x.read_text()) for x in (args.original,args.candidate)]
    if A['completed'] or A['failure']!="RuntimeError('Supported wave review budget')":raise ValueError('Explicit retained budget stop required')
    if not B['completed'] or not all(r['sources_unchanged'] and r['energy_passed'] for r in (A,B)):raise ValueError('Candidate complete and both energy/source valid required')
    for key in ('input','model','environment','initial_state'):
        if A[key]!=B[key]:raise ValueError('Exact unchanged physical origin required: '+key)
    for r in (A,B):
        if any(r['sources'].get(k)!=v for k,v in a.source_manifest().items()):raise ValueError('Physical source drift')
    end=A['accepted_end_s'];prefix={**B,'uniform_samples':[s for s in B['uniform_samples'] if s['time_s']<=end+1e-10]}
    result=compare(frame.assembly_frame(A),frame.assembly_frame(prefix));result.update(prefix_only=True,original_run_still_incomplete=True,prefix_end_s=end,missing_original_duration_s=A['protocol']['duration_s']-end,scope=__doc__)
    result['sources_and_inputs']={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (args.original,args.candidate,Path(__file__),Path('work/n09_routed_retrieval_campaign.py'),Path(frame.__file__))}
    args.output.mkdir();(args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(dict(passed=result['passed'],prefix_only=True,end_s=end))


if __name__=='__main__':main()
