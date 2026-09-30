"""Actual 810 kN routed-wave capacity root through subsequent slip/hold.

One bounded suffix from an exact saved state. No new impulse, force, material,
brake rating or artificial time hop. Whole scenario and event refinement remain
separate obligations. Source differences from the retained prefix are explicit.
"""
from dataclasses import asdict, replace
from pathlib import Path
import argparse, hashlib, time
import numpy as np
from scripts import artifact_json, n05_stiff_interval as stiff
from scripts import n09_capacity_release as release, n09_zero_slip_join as zero
from work import n09_branch_matrix_probe as loader, n09_direct_probe as probe


def sources():
    return {**probe.sources(),**{str(Path(x.__file__).resolve()):hashlib.sha256(Path(x.__file__).read_bytes()).hexdigest()
        for x in (release,zero,loader)},str(Path(__file__).resolve()):hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}


def main():
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--tolerance',type=float,default=1e-6);p.add_argument('--end',type=float,default=.4);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh capacity suffix required')
    old,m,e,s,fixed=loader.load(args.input);a=loader.cp.a;start=s;before=sources();began=time.perf_counter()
    if old['outcome']!='brake_capacity' or not old['energy_passed'] or not old['sources_unchanged']:
        raise ValueError('Energy-valid capacity-root prefix required')
    if any(old['sources'].get(k)!=v for k,v in a.source_manifest().items()):raise ValueError('Unchanged physical equations required')
    if artifact_json.normalize(asdict(m))!=old['model']:raise ValueError('Exact physical model required')
    if not s.drive.time<args.end<=.5:raise ValueError('Bounded later horizon required')
    args.output.mkdir();protocol=dict(scope=__doc__,sources=before,input_sha256=hashlib.sha256(args.input.read_bytes()).hexdigest(),
        original_sources=old['sources'],changed_prefix_sources={k:dict(old=v,new=before.get(k)) for k,v in old['sources'].items() if before.get(k)!=v},
        tolerance=args.tolerance,absolute_end_s=args.end,maximum_step_s=.0005,interval_s=.005,suffix_budget_s=600.,interval_budget_s=120.,
        brake_capacity_Nm=145.,heat_gate_J=10*args.tolerance,energy_gate_J=old['energy_gate_J'])
    (args.output/'protocol.json').write_text(artifact_json.dumps(protocol),encoding='utf-8')
    selected=release.select(m,e,s,'brake_capacity',(0.,145.),fixed)
    def friction(q,v):
        inc=a.d.ports.incidence(m.mechanical,q,'brake');speed=float(inc@v)
        return -inc*selected[1]*145.,np.array([0.,145.*max(0.,selected[1]*speed)])
    warmstate=replace(s.drive,mode='free')
    y,rhs,_=a.d.interval(m,warmstate,environment=e,fixed=fixed,isolated=True,clutch_capacity=0.,brake_capacity=145.,friction=friction,_event_probe=True)
    rhs(y);warm=time.perf_counter()-began;base=a.energy(m,e,start)
    rows=[];events=[];states=[asdict(s)];failure=None;pending='brake_capacity';peaks={}
    try:
        while s.drive.time<args.end-1e-12:
            if time.perf_counter()-began>600:raise RuntimeError('Capacity suffix review budget')
            s,row=stiff.advance(m,e,s,min(.005,args.end-s.drive.time),fixed=fixed,isolated=True,
                clutch_capacity=0.,brake_capacity=145.,tolerance=args.tolerance,maximum_step=.0005,
                mechanical_jacobian='finite',error_scale='uniform',capacity_release=pending,
                diagnostics=lambda d:dict(energy_error_J=abs(a.energy(m,e,replace(start,drive=d))-base),
                    material_speed_m_s=abs(d.v[6]),person_speed_m_s=abs(d.v[m.mechanical.size-7])))
            pending=None;rows.append(row);states.append(asdict(s))
            for k,v in row['accepted_midpoint_diagnostic_peaks'].items():peaks[k]=max(peaks.get(k,0.),v)
            event=row['event']
            if event:
                events.append(dict(time_s=s.drive.time,event=event,incoming_modes=s.modes))
                if event.endswith('zero_slip'):
                    s=zero.join(m,e,s,event,(0.,145.),fixed);states.append(asdict(s))
                elif event.endswith('capacity'):pending=event
                else:raise RuntimeError('Unexpected suffix event '+event)
                if len(events)>20:raise RuntimeError('Capacity suffix event chatter')
            print(dict(time_s=s.drive.time,event=event,modes=s.modes,wall_s=time.perf_counter()-began),flush=True)
    except Exception as exc:failure=repr(exc)
    result=dict(protocol=protocol,input=old['input'],model=old['model'],environment=old['environment'],sources=before,
        initial_state=asdict(start),final_state=asdict(s),states=states,intervals=rows,events=events,peaks=peaks,
        completed=failure is None,accepted_end_s=s.drive.time,failure=failure,wall_s=time.perf_counter()-began,warmup_s=warm,
        energy_gate_J=old['energy_gate_J'],energy_passed=bool(rows) and peaks['energy_error_J']<=old['energy_gate_J'],
        sources_unchanged=before==sources(),physical_route_qualified=False)
    (args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print({k:result[k] for k in ('completed','failure','accepted_end_s','energy_passed','wall_s','warmup_s')},flush=True)


if __name__=='__main__':main()
