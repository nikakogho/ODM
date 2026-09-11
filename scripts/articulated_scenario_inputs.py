"""Complete bounded initial-condition, receiver and hand-command input contract."""
from dataclasses import asdict
import json
import numpy as np
from scripts import articulated_model_inputs as inputs,body_drive_join as drive,body_capture_join as capture,variational_restart as common


def parse(raw):
    if not isinstance(raw,bytes) or len(raw)>524288:raise ValueError('Scenario JSON bytes within 512 KiB')
    doc=json.loads(raw,object_pairs_hook=common.unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('Nonfinite JSON')))
    inputs.exact(doc,('schema','model_document','receiver','initial_state','commands','duration','outer_dt','provenance'))
    if doc['schema']!='articulated-scenario-v1':raise ValueError('Known scenario schema')
    model,_=inputs.parse(common.canonical(doc['model_document']).encode());receiver=common.restore(capture.Receiver(),doc['receiver']);state=common.restore(drive.initial(model),doc['initial_state']);drive.validate(model,state)
    if state.time!=0 or min(state.environment_heat,state.clutch_heat,state.brake_heat)<0:raise ValueError('Initial scenario begins at zero; use restart for continuation')
    common.commands(doc['commands'])
    for key in ('duration','outer_dt'):
        if type(doc[key]) not in (int,float) or not np.isfinite(doc[key]):raise ValueError('Finite scenario interval')
    if not 0<doc['duration']<=1 or not 0<doc['outer_dt']<=model.electrical.transfer.dt:raise ValueError('Bounded scenario duration and electrical step')
    inputs.exact(doc['provenance'],('initial_state','receiver','commands'))
    for entry in doc['provenance'].values():
        inputs.exact(entry,('status','source'))
        if entry['status'] not in ('assumed','published','measured') or not isinstance(entry['source'],str) or not entry['source'].strip():raise ValueError('Explicit scenario provenance')
    return model,receiver,capture.State(capture.h.State(state)),doc


def document(model_document,receiver,state,commands,duration,outer_dt,provenance):
    doc=dict(schema='articulated-scenario-v1',model_document=model_document,receiver=asdict(receiver),initial_state=asdict(state),commands=commands,duration=duration,outer_dt=outer_dt,provenance=provenance)
    parse(common.canonical(doc).encode());return doc


if __name__=='__main__':
    import argparse
    from pathlib import Path
    from scripts.run_articulated_receiver_campaign import model
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Refusing overwrite')
    m=model();state=drive.initial(m);point,_=capture.hook(m,capture.State(capture.h.State(state)));receiver=capture.Receiver(center=tuple(map(float,point+np.array((.002,0.,0.)))),stiffness=1000.,damping=2.,capacity=1000.)
    source=dict(status='assumed',source='Synthetic bounded software fixture, not measured')
    record=document(inputs.document(m,'editable-articulated-fixture',{key:source for key in inputs.SECTIONS}),receiver,state,[dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=0.,isolated=False),dict(time=.02,request=-10.,clutch_capacity=1.,brake_capacity=0.,isolated=False)],.04,.0001,{key:source for key in ('initial_state','receiver','commands')})
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(common.canonical(record));print(a.output)
