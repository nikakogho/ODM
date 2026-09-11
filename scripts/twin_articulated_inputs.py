"""Complete editable SI articulated dual scenario, with explicit provenance."""
import json
from dataclasses import asdict,fields
from scripts import articulated_model_inputs as single,twin_articulated_receiver_restart as restart

c=restart.c;d=c.h.drive;common=restart.nested.common
SECTIONS=('cable','person','straps','contacts','routed_straps','joint_cones','cable_environment','drives','receivers','initial_state','commands')


def parse(raw):
    if not isinstance(raw,bytes) or len(raw)>1048576:raise ValueError('Bounded complete scenario JSON')
    doc=json.loads(raw,object_pairs_hook=common.unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('Nonfinite JSON')))
    single.exact(doc,('schema','name','units','model','receivers','initial_state','commands','dt','duration','provenance'))
    if doc['schema'] not in ('articulated-dual-scenario-v1','articulated-dual-scenario-v2') or doc['units']!='SI-radians' or not isinstance(doc['name'],str) or not doc['name'].strip():raise ValueError('Named SI scenario')
    single.exact(doc['provenance'],SECTIONS)
    for row in doc['provenance'].values():
        single.exact(row,('status','source'))
        if row['status'] not in ('assumed','published','measured') or not isinstance(row['source'],str) or not row['source'].strip():raise ValueError('Explicit per-section provenance')
    rawmodel=doc['model'];single.exact(rawmodel,('mechanical','drives'));body=rawmodel['mechanical'];single.exact(body,[f.name for f in fields(d.body.Model)])
    rawcable=body['cable'];legacy=doc['schema']=='articulated-dual-scenario-v1';single.exact(rawcable,('mechanical','outlets') if legacy else ('mechanical','outlets','line_models'))
    line_models=None if legacy or rawcable['line_models'] is None else single.collection(single.w.Model(),rawcable['line_models'])
    cable=d.body.twin.Model(common.restore(single.w.Model(),rawcable['mechanical']),common.restore(((0.,0.,0.),(0.,0.,0.)),rawcable['outlets']),line_models)
    person=body['person'];single.exact(person,('segments','gravity'))
    person=single.person.Model(single.collection(single.person.Segment(-1,1.,(1.,1.,1.)),person['segments']),common.restore((0.,0.,0.),person['gravity']))
    straps=single.collection(single.b.Strap((0.,0.,0.),0,(0.,0.,0.),0.,0.),body['straps'])
    contacts=single.collection(single.contact.Contact(0,(1.,1.,1.),(1.,0.,0.),0.,1.,0.,1.),body['contacts'])
    routes=single.collection(single.b.RoutedStrap((0.,0.,0.),0,(0.,0.,0.),0.,0.),body['routed_straps'])
    cones=single.collection(single.b.joint.Cone(1,(0.,1.,0.),(0.,1.,0.),1.,0.),body['joint_cones'])
    env=None;rawenv=body['cable_environment'];e=single.e
    template=e.Spring(e.Point('upper'),e.Point('hook'),0.,0.)
    if rawenv is not None:
        single.exact(rawenv,('mechanical','lines','common_springs'))
        expected_cable=asdict(cable)
        if legacy:expected_cable.pop('line_models')
        if common.canonical(rawenv['mechanical'])!=common.canonical(expected_cable):raise ValueError('Exact common cable environment model')
        if not isinstance(rawenv['lines'],list) or len(rawenv['lines'])!=2:raise ValueError('Two line environments')
        lines=[]
        for i,line in enumerate(rawenv['lines']):
            single.exact(line,[f.name for f in fields(e.Environment)]);mm=cable.component(i)
            if common.canonical(line['mechanical'])!=common.canonical(asdict(mm)):raise ValueError('Exact line environment model')
            lines.append(e.Environment(mm,single.collection(template,line['springs']),common.restore(e.dissipation.Parameters(),line['dissipation']),common.restore(e.bending.Parameters(),line['bending']),common.restore(e.self_contact.Parameters(),line['self_contact'])))
        env=d.body.environment.Environment(cable,tuple(lines),single.collection(template,rawenv['common_springs']))
    mechanics=d.body.Model(cable,person,straps,contacts,routes,cones,env,body['backend'])
    drives=single.collection(single.d.d.electrical.from_inputs(single.reference()),rawmodel['drives'])
    model=d.Model(mechanics,drives)
    receivers=single.collection(c.Receiver(),doc['receivers'])
    if len(receivers)!=2:raise ValueError('Two receivers')
    state=common.restore(d.initial(model),doc['initial_state']);d.validate(model,state)
    if state.time!=0:raise ValueError('Fresh scenario starts at zero; use complete restart for continuation')
    restart.nested.cable.schedule(doc['commands'])
    for key,maximum in (('duration',1.),('dt',min(x.transfer.dt for x in drives))):
        if type(doc[key]) not in (int,float) or not 0<doc[key]<=maximum:raise ValueError('Bounded duration and electrical step')
    if doc['commands'][-1]['time']>doc['duration']:raise ValueError('No unreachable commands beyond horizon')
    return model,receivers,c.State(c.h.State(state)),doc


def document(model,receivers,state,commands,dt,duration,name):
    if state.hybrid.modes is not None or state.hybrid.events or state.hybrid.projection_work or state.attachments!=(c.Attachment(),c.Attachment()):raise ValueError('Fresh scenario cannot discard hybrid or attachment history')
    result=dict(schema='articulated-dual-scenario-v2',name=name,units='SI-radians',model=asdict(model),receivers=[asdict(r) for r in receivers],initial_state=asdict(state.hybrid.drive),commands=commands,dt=dt,duration=duration,provenance={key:dict(status='assumed',source='Provisional numerical fixture, not measured or hardware-qualified') for key in SECTIONS})
    parse(common.canonical(result).encode());return result
