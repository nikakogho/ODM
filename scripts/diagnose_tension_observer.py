"""Quantify existing elastic-only observation on saved states, without rerunning."""
import argparse,json,sys,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import cable_observation as observer


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('run',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Refusing overwrite')
    summary=json.loads((a.run/'summary.json').read_text());frames=json.loads((a.run/'frames.json').read_text());m=observer.w.Model(**{k:tuple(v) if isinstance(v,list) else v for k,v in summary['model']['mechanical'].items()});eta=summary['environment']['dissipation']['strain_viscosity'];rows=[]
    for frame in frames:
        first=observer.tension(m,frame['q'],frame['v'],eta)[0];rows.append(dict(time=frame['time'],**first))
    result=dict(maximum_sampled_difference_n=max(abs(r['viscous']) for r in rows),rows=rows,input_hashes={str(a.run/name):hashlib.sha256((a.run/name).read_bytes()).hexdigest() for name in ('summary.json','frames.json')},scope='Saved-state constitutive traction diagnostic; not all-time peak, sensor calibration or drum reaction')
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2));print(result['maximum_sampled_difference_n'])
