"""Short undisturbed hold after fresh routed equilibrium; not retrieval."""
from dataclasses import asdict,replace
from pathlib import Path
import hashlib,time
import numpy as np
from scripts import n05_stiff_interval as stiff,artifact_json
from work.n09_route_development import supported_initial as initial
a=initial.a


def run(duration=.02,tolerance=1e-6,local_cells=16,maximum_step=.001,open_frame=False):
    src={**initial.sources(),__file__:hashlib.sha256(Path(__file__).read_bytes()).hexdigest()};began=time.perf_counter()
    c,m,e,s,fixed,report=initial.fixture(local_cells,open_frame=open_frame);mm=m.mechanical;start=s;base=a.energy(m,e,s)
    zero=replace(mm,gravity=(0.,0.,0.));gate=1e-6+1e-5*max(1.,a.w.potential(zero,np.asarray(s.drive.q))+e.potential(s.drive.q))
    worst=0.;intervals=[];frames=[];failure=None
    def diagnostic(d):
        return dict(energy_error_J=abs(a.energy(m,e,replace(s,drive=d))-base),person_displacement_m=abs(d.q[mm.size-7]-start.drive.q[mm.size-7]),
            carrier_displacement_m=abs(d.q[1]-start.drive.q[1]),person_speed_m_s=abs(d.v[mm.size-7]),carrier_speed_m_s=abs(d.v[1]))
    def save(state):frames.append(dict(time_s=state.drive.time,q=state.drive.q,v=state.drive.v,outputs=diagnostic(state.drive)))
    save(s);peaks={}
    try:
        while s.drive.time<duration-1e-12:
            if time.perf_counter()-began>600:raise RuntimeError('Routed hold case review budget')
            dt=min(.005,duration-s.drive.time)
            s,row=stiff.advance(m,e,s,dt,fixed=fixed,clutch_capacity=120.,brake_capacity=145.,isolated=True,
                tolerance=tolerance,maximum_step=maximum_step,method='BDF',mechanical_jacobian='held-local',error_scale='held-guide-v1',diagnostics=diagnostic)
            intervals.append(row);save(s)
            for k,v in row['accepted_midpoint_diagnostic_peaks'].items():peaks[k]=max(peaks.get(k,0.),v)
            worst=max(worst,peaks['energy_error_J'])
            if row['event']:raise RuntimeError('Unexpected equilibrium-hold transition: '+row['event'])
    except Exception as error:failure=repr(error)
    checks=dict(energy=worst<=gate,person_drift=peaks.get('person_displacement_m',float('inf'))<=.002,
        carrier_drift=peaks.get('carrier_displacement_m',float('inf'))<=.002,person_speed=peaks.get('person_speed_m_s',float('inf'))<=.005,
        carrier_speed=peaks.get('carrier_speed_m_s',float('inf'))<=.005)
    current={**initial.sources(),__file__:hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    return dict(completed=failure is None,passed=failure is None and all(checks.values()),failure=failure,checks=checks,
        accepted_end_s=s.drive.time,duration_s=duration,tolerance=tolerance,local_cells=local_cells,maximum_step=maximum_step,energy_error_J=worst,energy_gate_J=gate,peaks=peaks,
        frames=frames,intervals=intervals,input=c,model=asdict(m),environment=asdict(e),initial_state=asdict(start),final_state=asdict(s),package=report,
        sources=src,sources_unchanged=src==current,wall_s=time.perf_counter()-began,
        scope='Fresh routed undisturbed hold with transverse/attitude body guides; not retrieval, long holding, spatial qualification or free suspension')


if __name__=='__main__':
    out=Path('work/n09-routed-supported-hold16-v1')
    if out.exists():raise ValueError('Fresh output required')
    r=run();out.mkdir(parents=True);(out/'summary.json').write_text(artifact_json.dumps(r),encoding='utf-8')
    print({k:v for k,v in r.items() if k not in ('frames','intervals','input','model','environment','initial_state','final_state','sources','package')},flush=True)
