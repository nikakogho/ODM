"""Separate dimensioned refinement gates from conservation gates."""
import argparse,hashlib,json,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.run_selected_regression import sources


def compare(a,b,spatial=False):
    n,m=a['cells'],b['cells']
    if not a['gates']['completion'] or not b['gates']['completion'] or a['kind']!=b['kind'] or (m!=2*n if spatial else m!=n):raise ValueError('Complete matching scenarios and exact mesh pairing required')
    ta=np.asarray(a['sample_times_s']);tb=np.asarray(b['sample_times_s'])
    if len(ta)!=201 or not np.array_equal(ta,tb) or not np.all(np.isfinite(ta)) or np.any(np.diff(ta)<=0):raise ValueError('Matching finite strictly increasing sample clocks required')
    ya=np.asarray(a['sample_states']).reshape(201,2,n+1,3);yb=np.asarray(b['sample_states']).reshape(201,2,m+1,3)
    if not np.all(np.isfinite(ya)) or not np.all(np.isfinite(yb)):raise ValueError('Finite states required')
    if spatial:yb=yb[:,:,::2]
    norm=lambda z:float(np.max(np.linalg.norm(z,axis=-1)))
    position=norm(ya[:,0]-yb[:,0]);displacement=norm((ya[:,0]-ya[0,0])-(yb[:,0]-yb[0,0]));velocity=norm(ya[:,1]-yb[:,1])
    ea={c['segment']:c['times_s'][0] for c in a['crossing_events']};eb={c['segment']:c['times_s'][0] for c in b['crossing_events']}
    event_error=None
    if not spatial and a['kind']!='in-plane':
        if not ea or set(ea)!=set(eb):raise ValueError('Matching nonempty transition identities required')
        event_error=max(abs(ea[k]-eb[k]) for k in ea)
    passed=(displacement<=1e-4 and velocity<=1e-4) if spatial else (position<=1e-7 and velocity<=1e-5 and (event_error is None or event_error<=1e-6))
    return dict(passed=passed,position_error_m=position,displacement_error_m=displacement,velocity_error_m_s=velocity,first_crossing_error_s=event_error)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--baseline',type=Path,required=True);p.add_argument('--refined',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    files=list(a.baseline.glob('*.json'))+list(a.refined.glob('*.json'))
    def snapshot():return {**sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    before=snapshot();read=lambda root,kind,n,frac:json.loads((root/f'{kind}-{n}-{frac}.json').read_text())
    rows={}
    for n in (8,16,32,64):
        ar=a.baseline if n<64 else a.refined;br=a.baseline if 2*n<64 else a.refined
        rows[f'spatial-{n}-{2*n}']=compare(read(ar,'in-plane',n,.4),read(br,'in-plane',2*n,.4),True)
    rows['temporal-wave']=compare(read(a.baseline,'in-plane',16,.4),read(a.baseline,'in-plane',16,.2))
    for kind in ('release','retension'):rows[f'temporal-{kind}']=compare(read(a.refined,kind,16,.4),read(a.refined,kind,16,.2))
    report=dict(cases=rows,all_passed=all(r['passed'] for r in rows.values()),sources_unchanged=before==snapshot(),source_manifest=before)
    a.output.mkdir(parents=True);(a.output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8');print(rows)
