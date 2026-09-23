"""Bounded fresh operating-point candidate; no live-state reset or 3D solve."""
import copy
import numpy as np
from scipy.optimize import least_squares
from scripts import receiver_initial_state as initial,artifact_json
from scripts import vertical_receiver_candidate as candidate,stationary_receiver_residuals as audit

VARIABLES=('assembly_translation_y_m','current_A','bus_V','motor_angle_rad','duty')
EDITED_FIELDS=('equipment_q','person_q','terminal_position_m','current_A','bus_V','command')
RESIDUAL_SCALES=np.array([1.,1.,100.,1e4,1e3])


def solve(model,document,bounds,*,max_evaluations=100):
    if type(max_evaluations) is not int or not 1<=max_evaluations<=200:raise ValueError('Explicit bounded solve budget required')
    y,_,doc=initial.parse(artifact_json.dumps(document).encode(),model)
    if not isinstance(bounds,dict) or set(bounds)!=set(VARIABLES):raise ValueError('Exact named free-variable bounds required')
    for field in EDITED_FIELDS:
        if doc['provenance'][field]['status']!='assumed':raise ValueError('Only explicitly assumed fields may be adjusted by this candidate')
    limits=[]
    for key in VARIABLES:
        pair=bounds[key]
        if not isinstance(pair,(list,tuple)) or len(pair)!=2 or any(type(x) not in (int,float) or not np.isfinite(x) for x in pair) or pair[0]>=pair[1]:raise ValueError('Finite ordered native-number bounds required')
        limits.append(pair)
    cmd=doc['command'];d=model.base.drive_size;p=model.base.person.size
    velocities=np.r_[y[9:18],y[21:24],y[24+3*model.base.drive.mechanical.cells:24+6*model.base.drive.mechanical.cells],y[d+p:d+2*p]]
    if np.any(velocities!=0):raise ValueError('Fresh stationary-rate input required; never reset evolved velocities')
    if cmd['capacities_Nm'][0]<=0 or cmd['capacities_Nm'][1]!=0:raise ValueError('Explicit clutch-supported, brake-free candidate required')
    x0=np.array([0.,y[d-12],y[d-11],y[7],cmd['duty']]);lo,hi=np.array(limits).T
    if np.any(x0<lo) or np.any(x0>hi):raise ValueError('Original fresh input must lie within declared bounds')
    evaluate=candidate.evaluator();caps=tuple(map(float,cmd['capacities_Nm']));switches={k:cmd[k] for k in ('connected','isolated','dump')}
    original=y.copy();calls=0
    def state(x):
        z=original.copy();z[[1,19,d+1]]+=x[0];z[d-12]=x[1];z[d-11]=x[2];z[7]=x[3];return z
    def physical(x):return evaluate(model,state(x),float(x[4]),caps,**switches)
    def residual(x):
        nonlocal calls
        calls+=1;dy,_=physical(x)
        return dy[[22,15,16,d-12,d-11]]/RESIDUAL_SCALES
    before_dy,before_row=physical(x0);before=audit.assess(model,y,before_dy,before_row,caps)
    fit=least_squares(residual,x0,bounds=(lo,hi),x_scale=np.array([.001,100.,50.,.1,1.]),
        ftol=1e-13,xtol=1e-13,gtol=1e-13,max_nfev=max_evaluations)
    z=state(fit.x);dy,row=physical(fit.x);after=audit.assess(model,z,dy,row,caps)
    # Validate representation and every original unedited coordinate separately.
    values=initial.describe(model,z);allowed={1,19,d+1,d-12,d-11,7}
    fixed=all(z[i]==original[i] for i in range(len(y)) if i not in allowed)
    output=copy.deepcopy(doc);output['values']=values;output['command']['duty']=float(fit.x[4])
    output['name']=doc['name']+' / bounded vertical operating-point candidate'
    for field in EDITED_FIELDS:output['provenance'][field]=dict(status='assumed',source='Computed candidate operating point within explicit bounds; not measured or calibrated')
    restored,_,_=initial.parse(artifact_json.dumps(output).encode(),model)
    singular=np.linalg.svd(fit.jac*np.array([.001,100.,50.,.1,1.]),compute_uv=False)
    rank=int(np.sum(singular>singular[0]*1e-10)) if len(singular) and singular[0]>0 else 0
    accepted=bool(fit.success and after['instantaneous_hold_targets_met'] and fixed and np.array_equal(restored,z) and rank==len(VARIABLES) and row['modes']==(0,2))
    report=dict(accepted=accepted,solver_success=bool(fit.success),solver_message=str(fit.message),rhs_calls=calls,nfev=fit.nfev,
        variables=dict(zip(VARIABLES,map(float,fit.x))),bounds=copy.deepcopy(bounds),residual_scales=RESIDUAL_SCALES.tolist(),
        rank_scaled=rank,singular_values_scaled=singular.tolist(),fixed_state_coordinates_unchanged=fixed,
        before=before,after=after,backend='vertical-gravity-receiver-candidate-v1',
        scope='Fresh vertical clutch-supported operating point with five declared variables. Model/anchor/harness/cable fields and chemical/heat states unchanged. Not a general layout solver, continuation reset, steady battery state or physical qualification.')
    return output,report
