"""Strict editable JSON model input; no hidden insertion of physical defaults."""
from dataclasses import asdict,fields
import json
from scripts import body_winding_join as b,body_drive_join as d,articulated_body as person,body_surface_contact as contact,variational_restart as common
from experiments import variational_winding as w,variational_environment as e
from simulation.src.odm_sim.r30_winding_inputs import reference

SECTIONS=('mechanical','person','straps','contacts','routed_straps','cable_environment','electrical','joint_cones')


def exact(data,keys):
    if not isinstance(data,dict) or set(data)!=set(keys):raise ValueError('Exact input fields required: '+str(tuple(keys)))


def collection(template,rows):
    if not isinstance(rows,list) or len(rows)>128:raise ValueError('Explicit bounded collection required')
    return tuple(common.restore(template,row) for row in rows)


def parse(raw):
    if not isinstance(raw,bytes) or len(raw)>262144:raise ValueError('JSON bytes within 256 KiB required')
    doc=json.loads(raw,object_pairs_hook=common.unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('Nonfinite JSON')))
    exact(doc,('schema','name','units','model','provenance'))
    if doc['schema'] not in ('articulated-model-v1','articulated-model-v2') or doc['units']!='SI-radians' or not isinstance(doc['name'],str) or not doc['name'].strip():raise ValueError('Named SI/radian schema required')
    legacy=doc['schema']=='articulated-model-v1'
    exact(doc['provenance'],SECTIONS[:-1] if legacy else SECTIONS)
    for entry in doc['provenance'].values():
        exact(entry,('status','source'))
        if entry['status'] not in ('assumed','published','measured') or not isinstance(entry['source'],str) or not entry['source'].strip():raise ValueError('Explicit parameter status and source required')
    physical=doc['model'];exact(physical,('mechanical','electrical'));rawbody=physical['mechanical'];exact(rawbody,[f.name for f in fields(b.Model) if not (legacy and f.name=='joint_cones')])
    mm=common.restore(w.Model(),rawbody['mechanical']);rawperson=rawbody['person'];exact(rawperson,('segments','gravity'))
    segments=collection(person.Segment(-1,1.,(1.,1.,1.)),rawperson['segments']);human=person.Model(segments,common.restore((0.,0.,0.),rawperson['gravity']))
    strap=b.Strap((0.,0.,0.),0,(0.,0.,0.),0.,0.);straps=collection(strap,rawbody['straps'])
    contacts=collection(contact.Contact(0,(1.,1.,1.),(1.,0.,0.),0.,1.,0.,1.),rawbody['contacts'])
    routes=collection(b.RoutedStrap((0.,0.,0.),0,(0.,0.,0.),0.,0.),rawbody['routed_straps'])
    env=None;rawenv=rawbody['cable_environment']
    if rawenv is not None:
        exact(rawenv,[f.name for f in fields(e.Environment)])
        environmental_model=common.restore(w.Model(),rawenv['mechanical'])
        if environmental_model!=mm:raise ValueError('Environment may not duplicate a different cable model')
        springs=collection(e.Spring(e.Point('upper'),e.Point('hook'),0.,0.),rawenv['springs'])
        env=e.Environment(mm,springs,common.restore(e.dissipation.Parameters(),rawenv['dissipation']),common.restore(e.bending.Parameters(),rawenv['bending']),common.restore(e.self_contact.Parameters(),rawenv['self_contact']))
        for spring in springs:
            for endpoint in (spring.a,spring.b):
                if endpoint.body in ('person','lower'):raise ValueError('Use articulated straps/contact for person or lower-body attachments')
    cones=() if legacy else collection(b.joint.Cone(1,(0.,1.,0.),(0.,1.,0.),1.,0.),rawbody['joint_cones'])
    model=b.Model(mm,human,straps,contacts,routes,env,rawbody['backend'],cones)
    electrical=common.restore(d.d.electrical.from_inputs(reference()),physical['electrical'])
    return d.Model(model,electrical),doc


def document(model,name,provenance):
    result=dict(schema='articulated-model-v2',name=name,units='SI-radians',model=asdict(model),provenance=provenance)
    # Roundtrip asserts the output is complete; asdict alone is not validation.
    parse(common.canonical(result).encode());return result


if __name__=='__main__':
    import argparse
    from pathlib import Path
    from scripts.run_articulated_receiver_campaign import model
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Refusing overwrite')
    record=document(model(),'synthetic-articulated-launch-fixture',{key:dict(status='assumed',source='Provisional software test fixture, not measured or hardware-qualified') for key in SECTIONS})
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(common.canonical(record));print(a.output)
