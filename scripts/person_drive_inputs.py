"""Strict editable model inputs for the current rotating person/drive branch.

Model changes create new scenarios, never silently reinterpret a live state.
"""
from dataclasses import asdict,fields
import json
from scripts import carrier_person_join as join,ale_port_checkpoint as drive_inputs,articulated_model_inputs as old

SECTIONS=tuple(f.name for f in fields(join.Model))


def parse(raw):
    if not isinstance(raw,bytes) or len(raw)>524288:raise ValueError('Model JSON bytes within 512 KiB')
    doc=json.loads(raw,object_pairs_hook=old.common.unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('Nonfinite JSON')))
    old.exact(doc,('schema','name','units','model','provenance'))
    if doc['schema']!='rotating-person-model-v1' or doc['units']!='SI-radians' or not isinstance(doc['name'],str) or not doc['name'].strip():
        raise ValueError('Named rotating-person SI/radian model')
    old.exact(doc['provenance'],SECTIONS)
    for entry in doc['provenance'].values():
        old.exact(entry,('status','source'))
        if entry['status'] not in ('assumed','published','measured') or not isinstance(entry['source'],str) or not entry['source'].strip():
            raise ValueError('Explicit provenance status and source for every section')
    data=doc['model'];old.exact(data,SECTIONS);drive=drive_inputs.model_from(data['drive'])
    old.exact(data['person'],('segments','gravity'));b=join.legacy.b
    segments=old.collection(b.Segment(-1,1.,(1.,1.,1.)),data['person']['segments'])
    person=b.Model(segments,old.common.restore((0.,0.,0.),data['person']['gravity']))
    straps=old.collection(join.legacy.Strap((0.,0.,0.),0,(0.,0.,0.),0.,0.),data['straps'])
    routes=old.collection(join.legacy.RoutedStrap((0.,0.,0.),0,(0.,0.,0.),0.,0.),data['routed_straps'])
    contacts=old.collection(join.legacy.contact.Contact(0,(1.,1.,1.),(1.,0.,0.),0.,1.,0.,1.),data['contacts'])
    cones=old.collection(join.legacy.joint.Cone(1,(0.,1.,0.),(0.,1.,0.),1.,0.),data['joint_cones'])
    return join.Model(drive,person,straps,routes,contacts,cones),doc


def document(model,name,provenance):
    doc=dict(schema='rotating-person-model-v1',name=name,units='SI-radians',model=asdict(model),provenance=provenance)
    parse(old.common.canonical(doc).encode())
    return doc
