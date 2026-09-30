"""Clearance and local stability of the source-bound off-axis swivel states."""
from pathlib import Path
from dataclasses import replace
import argparse,json,hashlib,time
import numpy as np
from scripts import artifact_json
from work import n09_swivel_loaded_probe as loader,n09_swivel_rope_clearance as clearance,n09_swivel_offaxis_equilibrium as original


def main():
    p=argparse.ArgumentParser();p.add_argument('--initial',type=Path,required=True);p.add_argument('--states',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh off-axis audit required')
    saved=json.loads(args.states.read_text());before=loader.initial.sources()
    if not saved['sources_unchanged'] or saved['protocol']['sources']!=before or saved['protocol']['driver_sha256']!=hashlib.sha256(Path(original.__file__).read_bytes()).hexdigest():raise ValueError('Current source-bound static states required')
    if saved['protocol']['input_sha256']!=hashlib.sha256(args.initial.read_bytes()).hexdigest():raise ValueError('Same initial package required')
    c,m,e,s,fixed=loader.load(args.initial);initial=json.loads(args.initial.read_text());rows=[];began=time.perf_counter();args.output.mkdir()
    for row in saved['rows']:
        if not row.get('static_balance_pass'):continue
        q=np.array(row['q']);value=clearance.inspect(c,m,q,initial['report']);result=dict(angle_deg=row['receiver_rotation_deg'],clearance=value,brake_holds=row['brake_holds'])
        if abs(row['receiver_rotation_deg'])==30:
            spring=replace(e.base.springs[-1],a=replace(e.base.springs[-1].a,position=tuple(row['receiver_anchor_m'])))
            env=replace(e,base=replace(e.base,springs=(*e.base.springs[:-1],spring)));state=replace(s,drive=replace(s.drive,q=tuple(q)))
            result['stability']=loader.stability(m,env,state)
        rows.append(result);(args.output/(str(row['receiver_rotation_deg'])+'.json')).write_text(artifact_json.dumps(result),encoding='utf-8')
        print(dict(angle=result['angle_deg'],clear=value['clear'],stability=result.get('stability',{}).get('passed')),flush=True)
    result=dict(scope=__doc__,rows=rows,sources=before,sources_unchanged=before==loader.initial.sources(),wall_s=time.perf_counter()-began,
        initial_sha256=hashlib.sha256(args.initial.read_bytes()).hexdigest(),states_sha256=hashlib.sha256(args.states.read_bytes()).hexdigest(),
        script_sources={str(Path(p.__file__)):hashlib.sha256(Path(p.__file__).read_bytes()).hexdigest() for p in (loader,clearance,original)},
        driver_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),dynamic_retention_qualified=False)
    (args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')


if __name__=='__main__':main()
