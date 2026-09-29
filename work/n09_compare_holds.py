"""Common-clock complete hold comparison under the existing output gates."""
from pathlib import Path
import argparse,json,hashlib
from scripts import artifact_json
from work.n09_routed_retrieval_campaign import compare


def main():
    p=argparse.ArgumentParser();p.add_argument('base',type=Path);p.add_argument('fine',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh comparison required')
    runs=[json.loads(x.read_text()) for x in (args.base,args.fine)]
    for r in runs:
        if not r['passed'] or not r['sources_unchanged']:raise ValueError('Complete passing hold required')
    a,b=runs
    for key in ('input','model','environment','initial_state'):
        if a[key]!=b[key]:raise ValueError('Identical physical hold origin required: '+key)
    for key in ('sources','start_s','duration_s','input_sha256'):
        if a['protocol'][key]!=b['protocol'][key]:raise ValueError('Identical protocol scope required')
    expected=round(a['protocol']['duration_s']/.01)+1
    if any(len(r['uniform_samples'])!=expected for r in runs):raise ValueError('Full hold observation clock required')
    result=compare(a,b);result['peak_checks']={}
    for key,absolute,relative in [('guide_force_norm_N',2.,.005),('receiver_force_norm_N',2.,.005),('current_A',.2,0.),('guide_surface_speed_m_s',.005,0.)]:
        x,y=a['peaks'][key],b['peaks'][key];gate=absolute+relative*max(x,y);delta=abs(x-y)
        result['peak_checks'][key]=dict(difference=delta,gate=gate,passed=delta<=gate)
    result['peak_checks']['person_speed_m_s']=dict(difference=abs(a['peak_speed_m_s']-b['peak_speed_m_s']),gate=.005,passed=abs(a['peak_speed_m_s']-b['peak_speed_m_s'])<=.005)
    result['passed']=result['passed'] and all(r['passed'] for r in result['peak_checks'].values())
    result['inputs']={str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in (args.base,args.fine)}
    result['comparison_source_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    args.output.mkdir();(args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(result,flush=True)


if __name__=='__main__':main()
