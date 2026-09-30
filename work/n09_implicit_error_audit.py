"""Read-only localization of the failed fixed-step held-yaw diagnostic."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
from work import n09_swivel_loaded_initial as initial


def run(input_path,output):
    if output.exists():raise ValueError('Fresh error audit required')
    doc=json.loads(input_path.read_bytes());_,m,e,_,_,_=initial.seed();mm=m.mechanical
    # Metadata/index mapping only; this does not replay or re-qualify the source.
    names={1:'carrier_vertical',mm.size-7:'person_vertical',mm.swivel_index:'guide_yaw',mm.guide_index:'guide_spin',mm.size-2:'motor',mm.size-1:'gear'}
    rows=[]
    for first,second in zip(doc['cases'],doc['cases'][1:]):
        a=first['history'];b=second['history'];count=min(len(a),(len(b)+1)//2);q=[];v=[]
        for x,y in zip(a[:count],b[::2][:count]):
            if abs(x['time_s']-y['time_s'])>1e-12:raise ValueError('Matching comparison clocks required')
            q.append(np.array(x['q'])-y['q']);v.append(np.array(x['v'])-y['v'])
        qe=np.max(np.abs(q),axis=0);ve=np.max(np.abs(v),axis=0);index=int(np.argmax(ve))
        spatial=np.r_[0:3,7:7+3*mm.cells,mm.size-8:mm.size-5]
        rows.append(dict(coarse_step_s=first['step_s'],fine_step_s=second['step_s'],common_end_s=a[count-1]['time_s'],
            complete_pair=first['completed'] and second['completed'],largest_rate_index=index,largest_rate_name=names.get(index,'cable_coordinate'),largest_rate_error=float(ve[index]),
            spatial_position_error_m=float(max(qe[spatial])),spatial_velocity_error_m_s=float(max(ve[spatial])),yaw_angle_error_rad=float(qe[mm.swivel_index]),yaw_rate_error_rad_s=float(ve[mm.swivel_index]),guide_surface_speed_error_m_s=float(ve[mm.guide_index]*e.guide.outer_radius),
            energy_history=[dict(time_s=x['time_s'],energy_error_J=x['energy_error_J'],environment_heat_J=x['environment_heat_J']) for x in a[:count]]))
    result=dict(rows=rows,input_sha256=hashlib.sha256(input_path.read_bytes()).hexdigest(),source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        scope='Error localization only. Retains failed fixed-step energy/rate/runtime verdicts; prefix comparison is not completion.')
    output.mkdir(parents=True);(output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
    print([{k:v for k,v in r.items() if k!='energy_history'} for r in rows]);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args();run(args.input,args.output)
