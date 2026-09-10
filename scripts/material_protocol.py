"""Saved external conditions for a source-bound fixture continuation."""
from dataclasses import dataclass,asdict,fields
import hashlib
import json
from pathlib import Path
from work.material_runtime import contract
from simulation.src.odm_sim.stage12a2_energy_ports import finite
from simulation.src.odm_sim.measurement_record import unique_object


@dataclass(frozen=True)
class Protocol:
    cfl: float = .045
    dt_cap: float = .0001
    distance_error: float = 0.
    isolate_at: float | None = None
    brake_fault_at: float | None = None
    brake_fault_capacity: float = 10.

    def __post_init__(self):
        finite(self.cfl,'CFL',positive=True);finite(self.dt_cap,'step cap',positive=True)
        if self.cfl>.045 or self.dt_cap>.0001:raise ValueError('Unqualified numerical settings')
        finite(self.distance_error,'distance error');finite(self.brake_fault_capacity,'fault brake capacity',nonnegative=True)
        for value in (self.isolate_at,self.brake_fault_at):
            if value is not None:finite(value,'absolute fault time',nonnegative=True)

    def controls(self,time,command):
        result=dict(command);result['isolated']=self.isolate_at is not None and time>=self.isolate_at
        if self.brake_fault_at is not None and time>=self.brake_fault_at:result['brake']=min(result['brake'],self.brake_fault_capacity)
        return result

    def event_limit(self,time,dt):
        return min([dt]+[t-time for t in (self.isolate_at,self.brake_fault_at) if t is not None and t>time])


def source_digest():return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def dumps(data,s,cs,protocol,reference_energy):
    finite(reference_energy,'energy reference')
    payload=dict(model_restart=json.loads(contract.dumps(data,s,cs)),protocol=asdict(protocol),reference_energy=reference_energy)
    return json.dumps(dict(protocol_schema=1,protocol_source_sha256=source_digest(),payload_sha256=contract.digest(payload),payload=payload),sort_keys=True,allow_nan=False).encode()


def loads(raw):
    if not isinstance(raw,bytes) or len(raw)>8*1024*1024:raise ValueError('Bounded protocol JSON bytes required')
    def reject(value):raise ValueError('Nonfinite protocol JSON')
    doc=json.loads(raw,object_pairs_hook=unique_object,parse_constant=reject)
    if set(doc)!={'protocol_schema','protocol_source_sha256','payload_sha256','payload'} or type(doc['protocol_schema']) is not int or doc['protocol_schema']!=1:raise ValueError('Protocol schema')
    if doc['protocol_source_sha256']!=source_digest() or doc['payload_sha256']!=contract.digest(doc['payload']):raise ValueError('Protocol source/content mismatch')
    p=doc['payload']
    if set(p)!={'model_restart','protocol','reference_energy'} or set(p['protocol'])!={f.name for f in fields(Protocol)}:raise ValueError('Complete protocol fields required')
    protocol=Protocol(**p['protocol']);finite(p['reference_energy'],'energy reference')
    return (*contract.loads(json.dumps(p['model_restart'],allow_nan=False).encode()),protocol,p['reference_energy'])
