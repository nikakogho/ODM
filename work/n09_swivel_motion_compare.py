"""Common-clock output qualification for a completed supported yaw impulse.

Keeps prospective N-output-v1 engineering gates and the stricter local yaw/
node gates. A finite-duration time comparison is not mesh, keeper, slack,
whole-mission or physical validation.
"""
from pathlib import Path
import argparse,json,hashlib
import numpy as np
from scripts import artifact_json,n09_rolling_guide as guide
from work import n09_swivel_loaded_probe as loader,n09_swivel_jacobian_probe as campaign


def main():
    p=argparse.ArgumentParser();p.add_argument('--initial',type=Path,required=True);p.add_argument('--campaign',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh comparison required')
    saved=json.loads((args.campaign/'summary.json').read_text())
    if not saved['passed'] or not saved['sources_unchanged'] or saved['sources']!=campaign.sources():raise ValueError('Complete unchanged campaign required')
    A=json.loads((args.campaign/'probe-1e-07.json').read_text());B=json.loads((args.campaign/'probe-1e-08.json').read_text())
    if not all(r['completed'] and r['energy_passed'] for r in (A,B)):raise ValueError('Both accepted heat-audited cases required')
    c,m,e,s,fixed=loader.load(args.initial);mm=m.mechanical
    if A['initial_state']!=B['initial_state']:raise ValueError('Same physical initial state required')
    ta=[x['drive']['time'] for x in A['samples']];tb=[x['drive']['time'] for x in B['samples']]
    if len(ta)!=len(tb) or max(abs(np.array(ta)-tb))>1e-12:raise ValueError('Same clock required')
    measurements=[]
    for row in (A,B):
        values=[]
        for state in row['samples']:
            d=state['drive'];q=np.array(d['q']);v=np.array(d['v']);_,_,_,meta=guide.evaluate(mm,q,v,e.guide,e.order)
            hook=7+3*(mm.cells-1);receiver=e.base.springs[-1].evaluate(mm,q,v)[0][hook:hook+3]
            values.append(dict(q=q,v=v,guide=np.array(meta['owner_reaction_N']),receiver=receiver,penetration=meta['penetration_m']))
        measurements.append(values)
    qa=np.array([r['q'] for r in measurements[0]]);qb=np.array([r['q'] for r in measurements[1]])
    va=np.array([r['v'] for r in measurements[0]]);vb=np.array([r['v'] for r in measurements[1]])
    positions=np.r_[0:3,7:7+3*mm.cells,mm.size-8:mm.size-5]
    checks={}
    def check(name,error,gate):checks[name]=dict(error=float(error),gate=float(gate),passed=bool(error<=gate))
    check('all_spatial_positions_m',np.max(abs(qa[:,positions]-qb[:,positions])),1e-5)
    check('all_spatial_velocities_m_s',np.max(abs(va[:,positions]-vb[:,positions])),.005)
    check('yaw_angle_rad',np.max(abs(qa[:,mm.swivel_index]-qb[:,mm.swivel_index])),1e-5)
    check('yaw_rate_rad_s',np.max(abs(va[:,mm.swivel_index]-vb[:,mm.swivel_index])),.001)
    check('guide_surface_speed_m_s',e.guide.outer_radius*np.max(abs(va[:,mm.guide_index]-vb[:,mm.guide_index])),.005)
    for key in ('guide','receiver'):
        aa=np.array([r[key] for r in measurements[0]]);bb=np.array([r[key] for r in measurements[1]])
        check(key+'_force_vector_N',np.max(np.linalg.norm(aa-bb,axis=1)),2+.005*np.max(np.linalg.norm(bb,axis=1)))
    check('guide_load_global_peak_N',abs(A['peaks']['guide_load_N']-B['peaks']['guide_load_N']),2+.005*B['peaks']['guide_load_N'])
    result=dict(scope=__doc__,checks=checks,passed=all(r['passed'] for r in checks.values()),duration_s=ta[-1]-ta[0],sample_count=len(ta),
        sources=campaign.sources(),initial_sha256=hashlib.sha256(args.initial.read_bytes()).hexdigest(),driver_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        input_hashes={f:hashlib.sha256((args.campaign/f).read_bytes()).hexdigest() for f in ('summary.json','probe-1e-07.json','probe-1e-08.json')},
        spatial_qualified=False,physical_validation=False)
    args.output.mkdir();(args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(artifact_json.dumps({k:v for k,v in result.items() if k not in ('sources','input_hashes')}))


if __name__=='__main__':main()
