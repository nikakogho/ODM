"""Bounded collocated motor-position damping reference; not a real actuator."""
import argparse,hashlib,json,time
from pathlib import Path
import numpy as np
from scripts import n10_rotor_sync_reference as ref


def controller(origin,ratio,kp,kd):
    # Force and feedback are at the same motor coordinate. The prior failed
    # output-gear feedback used a different, backlash-separated coordinate.
    return lambda y:-kp*(y[0]-origin[0])/ratio-kd*y[2]/ratio


def run(parent,output):
    if output.exists():raise ValueError('Fresh collocated screen required')
    output.mkdir(parents=True);began=time.perf_counter();doc=json.loads(parent.read_bytes())
    historical=ref.provenance.verify(doc['source_manifest']);model=doc['model'];origin=ref.state(doc['final']);grid=np.arange(2001)*.001
    cases=[];failure=None
    try:
        for kp in (100.,1000.):
            inertia=model['mechanical']['motor_axial_inertia']*model['electrical']['gear']['ratio']**2+model['mechanical']['gear_axial_inertia']
            kd=2*(kp*inertia)**.5;policy=controller(origin,model['electrical']['gear']['ratio'],kp,kd)
            histories=[];runs=[];case=dict(kp_Nm_rad=kp,kd_Nm_s_rad=kd,passed=False,runs=runs);cases.append(case)
            for tol in (1e-8,1e-9):
                h,r=ref.integrate(model,origin,grid,controller=policy,tolerance=tol,deadline=began+120);histories.append(h)
                _,_,parts=ref.system(model,origin,policy);last=h[-101:]
                mesh_peak=max(abs(parts(y)[0]['torque']) for y in last)
                ready=bool(max(abs(last[:,3]))<.001 and max(abs(last[:,4]))<1. and mesh_peak<1.)
                runs.append(dict(tolerance=tol,ready_last_100ms=ready,peak_gear_speed_last_100ms=float(max(abs(last[:,3]))),peak_current_A=float(max(abs(h[:,4]))),peak_mesh_last_100ms_Nm=mesh_peak,final=h[-1].tolist(),**r))
            errors=np.max(abs(histories[0]-histories[1]),axis=0)
            case.update(pair_errors=errors.tolist(),passed=all(r['ready_last_100ms'] and r['passed'] for r in runs) and bool(np.all(errors[:5]<=np.array([1e-7,1e-7,1e-5,1e-5,1e-6]))))
            print(case,flush=True)
    except Exception as error:failure=repr(error)
    files=[parent,Path(__file__),Path(ref.__file__),Path(ref.mesh.__file__),Path(ref.loss.__file__),Path(ref.r08_circuit.__file__),Path(ref.r07_motor_gear.__file__),Path(ref.provenance.__file__)]
    result=dict(passed=failure is None and any(c['passed'] for c in cases),cases=cases,failure=failure,elapsed_s=time.perf_counter()-began,
        accepted_historical_controller_sources=historical,sources_and_input={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},hardware_safe=False,
        scope='Independent fixed-housing open-clutch rotor reference. No common-runtime powered synchronization, measured signals or finite clutch qualification.')
    (output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8');print({k:v for k,v in result.items() if k not in ('cases','sources_and_input','accepted_historical_controller_sources')},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('parent',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    raise SystemExit(0 if run(a.parent,a.output)['passed'] else 1)
