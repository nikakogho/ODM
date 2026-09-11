"""Complete provisional rigid lifecycle inputs, including observation convention."""
import json
from dataclasses import asdict
from scripts import variational_restart as contract,adaptive_trial,body_hold_guard
from experiments import variational_winding as w,variational_electrical as d,variational_environment as e,variational_capture as c,variational_supervisor as supervisor
from work.material_runtime import controller
from simulation.src.odm_sim.r30_winding_inputs import reference


def parse(raw):
    if not isinstance(raw,bytes) or len(raw)>524288:raise ValueError('Bounded complete JSON inputs')
    doc=json.loads(raw,object_pairs_hook=contract.unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('Finite JSON')))
    keys={'schema','name','units','model','environment','receiver','initial_state','controller_parameters','controller_period','observer','duration','dt_scale','tolerances','provenance'}
    if isinstance(doc,dict) and doc.get('schema')=='rigid-lifecycle-v2':keys.add('body_hold')
    if not isinstance(doc,dict) or set(doc)!=keys or doc['schema'] not in ('rigid-lifecycle-v1','rigid-lifecycle-v2') or doc['units']!='SI-radians' or not isinstance(doc['name'],str) or not doc['name'].strip():raise ValueError('Exact named SI lifecycle contract')
    if doc['schema']=='rigid-lifecycle-v2':contract.restore(body_hold_guard.Parameters(),doc['body_hold'])
    if doc['observer'] not in ('elastic','constitutive'):raise ValueError('Explicit local traction observation convention')
    m=contract.restore(d.Model(w.Model(),d.electrical.from_inputs(reference())),doc['model']);rawenv=doc['environment']
    if not isinstance(rawenv,dict) or set(rawenv)!={'mechanical','springs','dissipation','bending','self_contact'} or rawenv['mechanical']!=doc['model']['mechanical']:raise ValueError('Exact shared environmental model')
    if not isinstance(rawenv['springs'],list) or len(rawenv['springs'])>128:raise ValueError('Bounded explicit springs')
    springs=tuple(contract.restore(e.Spring(e.Point('upper'),e.Point('hook'),0.,0.),s) for s in rawenv['springs']);env=e.Environment(m.mechanical,springs,contract.restore(e.dissipation.Parameters(),rawenv['dissipation']),contract.restore(e.bending.Parameters(),rawenv['bending']),contract.restore(e.self_contact.Parameters(),rawenv['self_contact']));receiver=contract.restore(c.Receiver(),doc['receiver']);state=contract.restore(d.initial(m),doc['initial_state']);d.validate(m,state)
    if state.time!=0:raise ValueError('Initial input starts at zero; continuation needs complete source-bound state')
    params=contract.restore(controller.Parameters(),doc['controller_parameters']);clock=supervisor.Parameters(params,doc['controller_period']);tolerances=contract.restore(adaptive_trial.Tolerances(),doc['tolerances'])
    for key in ('duration','dt_scale'):
        if type(doc[key]) not in (int,float) or not 0<doc[key]<=({'duration':4.,'dt_scale':1.}[key]):raise ValueError('Bounded duration and timestep scale')
    if not isinstance(doc['provenance'],dict) or set(doc['provenance'])!= {'status','source'} or doc['provenance']['status'] not in ('assumed','published','measured') or not isinstance(doc['provenance']['source'],str) or not doc['provenance']['source'].strip():raise ValueError('Explicit provenance')
    return m,env,receiver,state,clock,tolerances,doc


def document(m,env,receiver,state,params,*,name,observer,duration=1.,period=.001,dt_scale=1.,tolerances=None):
    doc=dict(schema='rigid-lifecycle-v1',name=name,units='SI-radians',model=asdict(m),environment=asdict(env),receiver=asdict(receiver),initial_state=asdict(state),controller_parameters=asdict(params),controller_period=period,observer=observer,duration=duration,dt_scale=dt_scale,tolerances=asdict(tolerances or adaptive_trial.Tolerances()),provenance=dict(status='assumed',source='Provisional numerical fixture; no measured hardware data'))
    parse(contract.canonical(doc).encode());return doc
