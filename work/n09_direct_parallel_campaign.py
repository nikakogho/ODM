"""Four isolated processes; unchanged per-case settings and acceptance tests."""
from pathlib import Path
import argparse,json,subprocess,sys,time,os
from concurrent.futures import ThreadPoolExecutor
from scripts import artifact_json,n09_retrieval_comparison as comparison
from work import n09_direct_retrieval_campaign as campaign


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh campaign required')
    args.output.mkdir();before=campaign.sources();began=time.perf_counter()
    (args.output/'protocol.json').write_text(artifact_json.dumps(dict(cases=campaign.CASES,duration_s=6.2,per_case_budget_s=1500.,
        process_count=4,thread_limits=1,sources=before,scope=__doc__)),encoding='utf-8')
    def worker(case):
        name=case[0];output=args.output/name
        with (args.output/(name+'.log')).open('w',encoding='utf-8') as log:
            r=subprocess.run([sys.executable,'-m','work.n09_direct_retrieval_campaign','--case',name,'--output',str(output)],stdout=log,stderr=subprocess.STDOUT,
                env={**os.environ,'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1'})
        print(dict(case=name,exit_code=r.returncode,wall_s=time.perf_counter()-began),flush=True)
        return name,r.returncode
    with ThreadPoolExecutor(max_workers=4) as pool:codes=dict(pool.map(worker,campaign.CASES))
    results={};failures={}
    for name,_,_ in campaign.CASES:
        path=args.output/name/(name+'.json')
        if codes[name] or not path.exists():failures[name]='Worker failed or missing receipt';continue
        row=json.loads(path.read_text());results[name]=row
        if row.get('development_passed') is not True:failures[name]=row.get('failure',row.get('development_checks'))
    comparisons={}
    for name,x,y in [('time16','base16','time16'),('space16_32','base16','space32'),('space32_48','space32','space48')]:
        if x in results and y in results and x not in failures and y not in failures:
            comparisons[name]=comparison.assess(results[x],results[y])
    summary=dict(completed_cases=list(results),failures=failures,comparisons=comparisons,codes=codes,sources=before,sources_unchanged=before==campaign.sources(),
        required_numerical_comparisons_passed=not failures and len(comparisons)==3 and all(x['passed'] for x in comparisons.values()),
        wall_s=time.perf_counter()-began,N09_complete=False,full_mission_qualified=False,scope=__doc__)
    (args.output/'summary.json').write_text(artifact_json.dumps(summary),encoding='utf-8');print({k:v for k,v in summary.items() if k not in ('sources','comparisons')},flush=True)


if __name__=='__main__':main()
