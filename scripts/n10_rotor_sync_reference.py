"""Independent open-clutch fixed-housing rotor/current subsystem reference."""
import argparse
import hashlib
import json
from pathlib import Path
import time
from types import SimpleNamespace
import numpy as np
from scipy.integrate import solve_ivp
from simulation.src.odm_sim import r08_circuit,r07_motor_gear
from scripts import n10_mesh as mesh,n10_drive_loss as loss,n10_completed_parent_provenance as provenance


def state(s):
    d=s['drive'];return np.array([*d['q'][-2:],*d['v'][-2:],d['circuit'][0]],dtype=float)


def system(model,origin,controller=None):
    if controller not in (None,'short') and not callable(controller):raise ValueError('Explicit coast, passive short or controller required')
    g=SimpleNamespace(**model['electrical']['gear']);c=r08_circuit.Circuit(**g.circuit);g.circuit=c
    mm=model['mechanical'];jm=mm['motor_axial_inertia'];jg=mm['gear_axial_inertia']
    if (jm,jg)!=(c.inertia,g.output_inertia):raise ValueError('Exact separately owned axial inertias required')
    p=mesh.Parameters(**model['mesh_contact']);lp=loss.Parameters(**model['drive_loss']);gain=model['electrical']['current_gain']
    def parts(y):
        qm,qg,wm,wg,i=y[:5];contact=mesh.evaluate(p,g,qm/g.ratio-qg,wm/g.ratio-wg)
        drag=loss.evaluate(lp,float(contact['torque']),float(wg),0.)
        demand=0. if controller in (None,'short') else max(-1.,min(1.,controller(y[:5])/(g.ratio*c.kt)))
        voltage=0. if controller in (None,'short') else c.kt*wm+(c.motor_resistance+c.esc_resistance)*demand+gain*(demand-i)
        if abs(voltage)>42.:raise ValueError('Reference exceeds declared conservative voltage headroom')
        resistance=c.snubber_resistance if controller is None else c.esc_resistance
        heat=(c.motor_resistance+resistance)*i*i+c.viscous*wm*wm+g.output_viscous*wg*wg+contact['loss']+drag['gear_heat_W']
        return contact,drag,voltage,resistance,heat
    def rhs(t,y):
        qm,qg,wm,wg,i=y[:5];contact,drag,voltage,resistance,heat=parts(y)
        return np.array([wm,wg,(c.kt*i-contact['torque']/g.ratio-c.viscous*wm)/jm,
            (contact['torque']-g.output_viscous*wg+drag['gear_torque_Nm'])/jg,
            (voltage-(c.motor_resistance+resistance)*i-c.kt*wm)/c.inductance,heat,voltage*i])
    def energy(y):
        return .5*jm*y[2]**2+.5*jg*y[3]**2+.5*c.inductance*y[4]**2+parts(y)[0]['energy']
    return rhs,energy,parts


def integrate(model,origin,times,*,controller=None,tolerance=1e-8,deadline=None):
    rhs,energy,parts=system(model,origin,controller);initial=np.r_[origin,0.,0.]
    def bounded(t,y):
        if deadline is not None and time.perf_counter()>deadline:raise RuntimeError('Rotor reference total review budget')
        return rhs(t,y)
    sol=solve_ivp(bounded,(0.,float(times[-1])),initial,method='Radau',rtol=tolerance,
        atol=np.array([1e-12]*5+[1e-15]*2)*(tolerance/1e-8),max_step=.0005,t_eval=times)
    if not sol.success or sol.y.shape[1]!=len(times):raise RuntimeError('Complete rotor reference required')
    errors=np.array([energy(y)+y[5]-y[6]-energy(initial) for y in sol.y.T])
    return sol.y.T,dict(maximum_energy_error_J=float(max(abs(errors))),evaluations=sol.nfev,
        maximum_terminal_voltage_V=float(max(abs(parts(y)[2]) for y in sol.y.T)),
        passed=bool(max(abs(errors))<=1e-9))


def run(parent,waiting,output,*,passive=False):
    if output.exists():raise ValueError('Fresh reference output required')
    output.mkdir(parents=True);began=time.perf_counter();doc=json.loads(parent.read_bytes());wait=json.loads(waiting.read_bytes())
    historical=provenance.verify(doc['source_manifest']);model=doc['model'];origin=state(wait['initial'])
    if wait['initial']!=doc['final'] or not wait['sources_unchanged'] or wait['failure'] is not None:
        raise ValueError('Actual completed held-wait prefix required')
    times=np.r_[0.,[r['state']['drive']['time']-wait['initial']['drive']['time'] for r in wait['rows']]]
    expected=np.array([origin,*[state(r['state']) for r in wait['rows']]])
    histories=[];runs=[]
    for tol in (1e-8,1e-9):
        history,receipt=integrate(model,origin,times,tolerance=tol,deadline=began+120);histories.append(history);runs.append(receipt)
    errors=np.max(abs(histories[1][:,:5]-expected),axis=0);pair=np.max(abs(histories[0][:,:5]-histories[1][:,:5]),axis=0)
    gates=np.array([1e-6,1e-6,1e-4,1e-4,1e-5]);parity=bool(np.all(errors<=gates) and np.all(pair<=gates/10) and all(r['passed'] for r in runs))
    candidates=[]
    if parity:
        grid=np.arange(2001)*.001
        choices=((None,None,1e-8),(None,None,1e-9)) if passive else ((2.,1.,1e-8),(10.,2.,1e-8),(50.,5.,1e-8))
        for kp,kd,tol in choices:
            if time.perf_counter()-began>120:raise RuntimeError('Rotor design review budget')
            controller='short' if passive else lambda y,kp=kp,kd=kd:-kp*(y[1]-origin[1])-kd*y[3]-.1*(y[2]/model['electrical']['gear']['ratio']-y[3])
            h,r=integrate(model,origin,grid,controller=controller,tolerance=tol,deadline=began+120)
            _,_,parts=system(model,origin,controller)
            last=h[-101:];mesh_peak=max(abs(parts(y)[0]['torque']) for y in last)
            ready=bool(max(abs(last[:,3]))<.001 and max(abs(last[:,4]))<1. and mesh_peak<1.)
            candidates.append(dict(kp_Nm_rad=kp,kd_Nm_s_rad=kd,controller='passive_zero_terminal_voltage' if passive else 'output_PD',tolerance=tol,ready_last_100ms=ready,
                peak_gear_speed_last_100ms=float(max(abs(last[:,3]))),peak_current_A=float(max(abs(h[:,4]))),
                peak_mesh_last_100ms_Nm=mesh_peak,final=h[-1].tolist(),**r))
    files=(parent,waiting,Path(__file__),Path(mesh.__file__),Path(loss.__file__),Path(r08_circuit.__file__),Path(r07_motor_gear.__file__),Path(provenance.__file__))
    result=dict(passed=parity,full_plant_parity=parity,errors=errors.tolist(),limits=gates.tolist(),pair_errors=pair.tolist(),coast_runs=runs,
        candidates=candidates,elapsed_s=time.perf_counter()-began,accepted_historical_controller_sources=historical,
        inputs_and_sources={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},hardware_safe=False,
        scope='Independent held-housing, open-clutch rotor reference and provisional exact-state synchronization search. Candidate readiness is not a common-runtime or real clutch pass.')
    (output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8');print({k:v for k,v in result.items() if k not in ('inputs_and_sources','accepted_historical_controller_sources')},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('parent',type=Path);p.add_argument('waiting',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--passive',action='store_true');a=p.parse_args()
    raise SystemExit(0 if run(a.parent,a.waiting,a.output,passive=a.passive)['passed'] else 1)
