"""Strict, editable finite-receiver design inputs; creates fresh scenarios only."""
import json
from dataclasses import asdict
from scripts import person_drive_inputs as person_inputs,compliant_receiver_person as receiver


FIELDS=('anchor','stiffness','damping')


def parse(raw):
    if not isinstance(raw,bytes) or len(raw)>1048576:raise ValueError('Finite receiver design JSON within 1 MiB')
    doc=json.loads(raw,object_pairs_hook=person_inputs.old.common.unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('Finite JSON required')))
    exact=person_inputs.old.exact;exact(doc,('schema','name','units','person_design','receiver','receiver_provenance'))
    if doc['schema']!='compliant-receiver-person-design-v1' or doc['units']!='SI-radians' or not isinstance(doc['name'],str) or not doc['name'].strip():raise ValueError('Named SI receiver design')
    base,_=person_inputs.parse(person_inputs.old.common.canonical(doc['person_design']).encode())
    exact(doc['receiver'],FIELDS);exact(doc['receiver_provenance'],FIELDS)
    for field in FIELDS:
        if not isinstance(doc['receiver'][field],list):raise ValueError('Explicit three-axis receiver arrays')
        entry=doc['receiver_provenance'][field];exact(entry,('status','source'))
        if entry['status'] not in ('assumed','published','measured') or not isinstance(entry['source'],str) or not entry['source'].strip():raise ValueError('Explicit receiver parameter provenance')
    model=receiver.Model(base,**{k:tuple(doc['receiver'][k]) for k in FIELDS})
    return model,doc


def document(model,person_design,name,receiver_provenance):
    base,_=person_inputs.parse(person_inputs.old.common.canonical(person_design).encode())
    if base!=model.base:raise ValueError('Nested design must match the exact receiver base model')
    doc=dict(schema='compliant-receiver-person-design-v1',name=name,units='SI-radians',person_design=person_design,receiver={k:list(getattr(model,k)) for k in FIELDS},receiver_provenance=receiver_provenance)
    restored,_=parse(person_inputs.old.common.canonical(doc).encode())
    if restored!=model:raise ValueError('Exact model roundtrip required')
    return doc
