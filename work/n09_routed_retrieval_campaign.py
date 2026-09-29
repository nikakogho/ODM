"""Routed 50 mm retrieve/stop/hold comparison, with explicit ideal inlet.

Prospective 1200 s per full 6.2 s case, up to three cases (3600 s campaign).
This extends the old 600 s development probe only after a complete Radau
preload/release run. It is NOT complete N09 or a physical winding-route seal.
"""
from pathlib import Path
import hashlib,json,time,unittest
import numpy as np
from scripts import n05_stiff_interval as stiff,n09_rolling_guide as rolling,artifact_json
from work.n09_route_development import retrieve_probe as probe


def measurements(m,e,d):
    mm=m.mechanical;q=np.array(d.q);v=np.array(d.v);hook=7+3*(mm.cells-1)
    _,_,_,g=rolling.evaluate(mm,q,v,e.guide,e.order)
    receiver=e.base.springs[-1].evaluate(mm,q,v)[0][hook:hook+3]
    values=dict(person_position=q[mm.size-8:mm.size-5],person_velocity=v[mm.size-8:mm.size-5],
        carrier_position=q[:3],carrier_velocity=v[:3],hook_position=q[hook:hook+3],hook_velocity=v[hook:hook+3],
        receiver_force=receiver,guide_force=g['owner_reaction_N'])
    for i,spring in enumerate(e.base.springs[:-1]):values['strap'+str(i)+'_force']=spring.evaluate(mm,q,v)[0][mm.size-8:mm.size-5]
    result={name+'_'+str(j):float(x) for name,value in values.items() for j,x in enumerate(value)}
    result.update(current_A=d.circuit[0],paid_length_m=q[6],paid_rate_m_s=v[6],guide_angle_rad=q[mm.guide_index],
        guide_surface_speed_m_s=v[mm.guide_index]*e.guide.outer_radius,
        guide_force_norm_N=float(np.linalg.norm(g['owner_reaction_N'])),receiver_force_norm_N=float(np.linalg.norm(receiver)))
    return result


def compare(A,B):
    sa=A['uniform_samples'];sb=B['uniform_samples']
    if len(sa)!=len(sb) or max(abs(x['time_s']-y['time_s']) for x,y in zip(sa,sb))>1e-9:raise ValueError('Complete identical observation clocks required')
    rows={}
    names=sa[0]['outputs']
    for prefix,limit in [('person_position',.002),('carrier_position',.002),('hook_position',.002),
                         ('person_velocity',.005),('carrier_velocity',.005),('hook_velocity',.005),
                         ('receiver_force',2.),('guide_force',2.),('strap0_force',2.),('strap1_force',2.)]:
        xa=np.array([[x['outputs'][prefix+'_'+str(j)] for j in range(3)] for x in sa]);xb=np.array([[x['outputs'][prefix+'_'+str(j)] for j in range(3)] for x in sb])
        error=np.linalg.norm(xa-xb,axis=1);gate=np.full(len(error),limit)
        if 'force' in prefix:gate+=.005*np.maximum(np.linalg.norm(xa,axis=1),np.linalg.norm(xb,axis=1))
        rows[prefix]=dict(maximum=float(max(error)),gate_ratio=float(max(error/gate)),passed=bool(np.all(error<=gate)))
    for key,limit in [('current_A',.2),('paid_length_m',.002),('paid_rate_m_s',.005),('guide_angle_rad',.005),('guide_surface_speed_m_s',.005)]:
        error=max(abs(x['outputs'][key]-y['outputs'][key]) for x,y in zip(sa,sb));rows[key]=dict(maximum=error,gate=limit,passed=error<=limit)
    return dict(checks=rows,passed=all(x['passed'] for x in rows.values()),scope='Complete common-clock body, endpoint, material, guide and load-vector histories. Event/peak comparisons also required before qualification.')


def observer(original_advance,samples,hold):
    def advance(m,e,state,duration,**kwargs):
        diagnostic=kwargs.get('diagnostics')
        def full(d):
            values=measurements(m,e,d)
            if kwargs.get('isolated'):hold['speed']=max(hold['speed'],float(np.linalg.norm(d.v[m.mechanical.size-8:m.mechanical.size-5])))
            return {**({} if diagnostic is None else diagnostic(d)),**values}
        def sample(s):samples.append(dict(time_s=s.drive.time,outputs=measurements(m,e,s.drive),q=s.drive.q,v=s.drive.v))
        now=state.drive.time
        if not samples:sample(state)
        absolute=np.arange(int(np.floor((now+1e-10)/.01))+1,int(np.floor((now+duration+1e-10)/.01))+1)*.01
        times=np.clip(absolute-now,0.,duration)
        end,row=original_advance(m,e,state,duration,**{**kwargs,'diagnostics':full,'sample_times':times,'on_sample':sample})
        row['adapter_requested_method']=row['method'];row['method']='Radau'
        return end,row
    return advance


def main():
    out=Path('work/n09-routed-retrieval-campaign-v3')
    if out.exists():raise ValueError('Fresh output required')
    prerequisite=json.loads(Path('work/n09-radau-preload-v1/join.json').read_text())
    if not prerequisite['completed'] or not prerequisite['energy_passed'] or not prerequisite['sources_unchanged']:raise ValueError('Completed preload/release prerequisite required')
    out.mkdir();source={**probe.sources(),__file__:hashlib.sha256(Path(__file__).read_bytes()).hexdigest()};original_solve=stiff.solve_ivp;original_advance=stiff.advance;all_results=[]
    with (out/'tests.log').open('w',encoding='utf-8') as log:
        tested=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(['scripts.test_n09_routed_observer','scripts.test_n09_zero_slip_join']))
    if not tested.wasSuccessful() or tested.skipped:raise RuntimeError('Observer/comparison regression failed')
    def solve(fun,span,state,**kwargs):return original_solve(fun,span,state,**{**kwargs,'method':'Radau'})
    try:
        stiff.solve_ivp=solve
        for name,cells,tol in [('base16',16,1e-6),('time16',16,1e-7),('space32',32,1e-6)]:
            samples=[];hold={'speed':0.}
            stiff.advance=observer(original_advance,samples,hold);r=probe.run(6.2,cells,tol,budget=1200.);r['uniform_samples']=samples;r['actual_solver']='Radau'
            r['campaign_sources']=source;r['campaign_sources_unchanged']=source=={**probe.sources(),__file__:hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
            rise=r['frames'][-1]['outputs']['person_displacement_m'];isolated=any(x['event']=='drive_isolated' for x in r['events'])
            r['development_checks']=dict(completed=r['completed'],energy=r['energy_passed'],source=r['sources_unchanged'] and r['campaign_sources_unchanged'],
                preload=r['control']['released'],isolated=isolated,travel=abs(rise-.05)<=.01,hold_speed=isolated and hold['speed']<=.005)
            r['peak_isolated_person_speed_m_s']=hold['speed'];r['development_passed']=all(r['development_checks'].values())
            (out/(name+'.json')).write_text(json.dumps(artifact_json.normalize(r),separators=(',',':'),allow_nan=False),encoding='utf-8')
            print(name,dict(checks=r['development_checks'],failure=r['failure'],end_s=r['accepted_end_s'],rise=rise,wall_s=r['wall_s']),flush=True);all_results.append(r)
            if not r['development_passed']:break
    finally:stiff.solve_ivp=original_solve;stiff.advance=original_advance
    comparisons={}
    if len(all_results)>=2 and all(x['completed'] for x in all_results[:2]):comparisons['time16']=compare(all_results[0],all_results[1])
    if len(all_results)==3 and all(x['completed'] for x in all_results):comparisons['space16_32']=compare(all_results[0],all_results[2])
    summary=dict(cases=[{k:r[k] for k in ('development_checks','development_passed','accepted_end_s','failure','wall_s')} for r in all_results],comparisons=comparisons,
        physical_route_qualified=False,full_mission_qualified=False,
        remaining='Ideal inlet, finite-guide architecture, event/peak qualification, numerical restarts, complete lifecycle and physical evidence remain open')
    (out/'summary.json').write_text(artifact_json.dumps(summary),encoding='utf-8')


if __name__=='__main__':main()
