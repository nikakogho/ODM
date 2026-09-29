"""Prospective engineering-output comparisons; missing outputs stay unassessed."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
from scripts import artifact_json


def read(path):return json.loads(path.read_text(encoding='utf-8'))


def vector_comparison(a,b,absolute,relative=0.):
    a=np.asarray(a);b=np.asarray(b)
    if a.shape!=b.shape or not np.all(np.isfinite(a)) or not np.all(np.isfinite(b)):raise ValueError('Finite aligned output arrays required')
    delta=np.linalg.norm(a-b,axis=-1);limit=absolute+relative*np.maximum(np.linalg.norm(a,axis=-1),np.linalg.norm(b,axis=-1))
    return dict(passed=bool(np.all(delta<=limit)),maximum_difference=float(np.max(delta)),maximum_normalized_error=float(np.max(delta/limit)))


def compare(a,b):
    for key in ('kind','length_m','ea_N','density_kg_m','viscosity_N_s','added_kg','gravity','external','fixed_last','duration_s'):
        # Equivalent endpoint-force algebra cancels the element half-mass.
        # Only roundoff in that derived force is allowed, not input changes.
        if key=='external' and np.allclose(a['config'][key],b['config'][key],atol=8*np.finfo(float).eps,rtol=8*np.finfo(float).eps):continue
        if not np.array_equal(a['config'][key],b['config'][key]):raise ValueError('Same physical subcase required: '+key)
    if [r['time_s'] for r in a['samples']]!=[r['time_s'] for r in b['samples']]:raise ValueError('Same sample clock required')
    checks={}
    for key,absolute,relative in (('endpoint_position_m',.002,0.),('endpoint_velocity_m_s',.005,0.),('endpoint_force_N',2.,.005)):
        checks[key]=vector_comparison([r[key] for r in a['samples']],[r[key] for r in b['samples']],absolute,relative)
    for key,absolute,relative in (('endpoint_force_N',2.,.005),('endpoint_speed_m_s',.005,0.)):
        checks['peak_'+key]=vector_comparison(np.array(a['extrema'][key])[:,None],np.array(b['extrema'][key])[:,None],absolute,relative)
    impulse=np.array([r['endpoint_impulse_N_s'] for r in a['samples']])-np.array([r['endpoint_impulse_N_s'] for r in b['samples']])
    diagnostics=dict(impulse_difference_N_s=float(np.max(np.linalg.norm(impulse,axis=-1))))
    na=a['config']['cells'];nb=b['config']['cells']
    if nb%na==0:
        for key in ('node_position_m','node_velocity_m_s'):
            if key not in a['samples'][0] or key not in b['samples'][0]:continue
            aa=np.array([r[key] for r in a['samples']]);bb=np.array([r[key] for r in b['samples']]);u=np.linspace(0,1,nb+1);coarse=np.linspace(0,1,na+1)
            interp=np.array([[np.interp(u,coarse,frame[:,i]) for i in range(3)] for frame in aa]).transpose(0,2,1)
            diagnostics[key+'_interpolated_difference']=float(np.max(np.linalg.norm(interp-bb,axis=-1)))
    return dict(passed=bool(a['passed'] and b['passed'] and all(r['passed'] for r in checks.values())),checks=checks,diagnostics=diagnostics,
        scope='Common sampled endpoint histories and independently sampled peaks; not every continuous-time difference, internal-node qualification or missing component outputs')


def campaign(root,refined=None):
    summary=read(root/'summary.json');kinds=sorted({row['name'].rsplit('-',1)[0] for row in summary['cases']});rows=[]
    for kind in kinds:
        cases={n:read(root/f'{kind}-{n}.json') for n in (1,8,16,32)}
        coarse=compare(cases[1],cases[32]);first=compare(cases[8],cases[16]);second=compare(cases[16],cases[32]);temporal={}
        if refined:
            for n in (16,32):temporal[str(n)]=compare(cases[n],read(refined/f'{kind}-{n}.json'))
        spatial=first['passed'] and second['passed'];time_ok=bool(temporal) and all(r['passed'] for r in temporal.values())
        if not spatial or (temporal and not time_ok):decision='inconclusive: detailed reference not qualified for these outputs'
        elif not coarse['passed']:decision='detail required for at least one endpoint output; scope remains this fixed-material subcase'
        elif time_ok:decision='reduced model adequate for these tested endpoint outputs only'
        else:decision='spatial agreement only; temporal check not yet run at this material setting'
        rows.append(dict(kind=kind,decision=decision,coarse_vs_32=coarse,mesh_8_vs_16=first,mesh_16_vs_32=second,temporal=temporal,
            unassessed=['motor current','body orientation','harness force','capture outcome','payout/retrieval','3D slack-loop contact','lifecycle event convergence']))
    return dict(campaign=str(root),numerical_campaign_pass=summary['passed'],decisions=rows)


def run(roots,nominal,refined,output):
    if output.exists():raise ValueError('Fresh output required')
    reports=[campaign(root,refined if root.resolve()==nominal.resolve() else None) for root in roots]
    paths=[p for root in (*roots,refined) for p in root.glob('*.json')]+[Path(__file__)]
    hashes={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    result=dict(reports=reports,sources=hashes,historical_nodal_velocity_gate='still failed; not replaced by N-output-v1',
        complete_system_qualified=False,scope='Fidelity decisions for explicitly isolated subcases; no closure of N09 or R40')
    output.mkdir(parents=True);(output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    for report in reports:print(dict(campaign=report['campaign'],decisions={r['kind']:r['decision'] for r in report['decisions']}),flush=True)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--campaign',action='append',type=Path,required=True);p.add_argument('--nominal',type=Path,required=True);p.add_argument('--refined',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args();run(args.campaign,args.nominal,args.refined,args.output)
