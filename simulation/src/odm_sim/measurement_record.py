"""Strict evidence import scaffolding; does not fit or certify physical data."""
from dataclasses import dataclass
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path


UNITS = {'time':'s', 'length':'m', 'force':'N', 'torque':'N m',
         'angle':'rad', 'angular_speed':'rad/s', 'linear_speed':'m/s',
         'voltage':'V', 'current':'A', 'temperature':'K', 'mass':'kg'}


def number(value, name, nonnegative=False):
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value):
        raise ValueError(f'{name}: finite numeric value required')
    if nonnegative and value<0: raise ValueError(f'{name}: nonnegative value required')
    return float(value)


def text(value,name):
    if not isinstance(value,str) or not value.strip(): raise ValueError(f'{name}: nonempty string required')
    return value


def exact_keys(record,expected,name):
    if not isinstance(record,dict) or set(record)!=set(expected):
        raise ValueError(f'{name}: expected keys {sorted(expected)}')


def unique_object(pairs):
    result={}
    for key,value in pairs:
        if key in result: raise ValueError(f'Duplicate JSON key: {key}')
        result[key]=value
    return result


@dataclass(frozen=True)
class ImportedRecord:
    raw_bytes: bytes
    sha256: str
    record_id: str
    experiment_group: str
    origin: str
    partition: str
    sample_count: int
    start_s: float
    end_s: float

    def document(self):
        """Return a fresh owned parse; callers cannot mutate the retained bytes."""
        return json.loads(self.raw_bytes)


def parse_record(raw):
    if not isinstance(raw,bytes): raise ValueError('Import exact source bytes')
    try: data=json.loads(raw,object_pairs_hook=unique_object)
    except (ValueError,UnicodeError) as exc: raise ValueError('Invalid JSON evidence') from exc
    exact_keys(data,('schema_version','record_id','experiment_group','origin','partition',
                     'acquired_at','specimen_id','procedure_id','configuration_sha256',
                     'operator_or_source','time_s','channels','notes'),'record')
    if type(data['schema_version']) is not int or data['schema_version']!=1: raise ValueError('Unsupported schema version')
    for key in ('record_id','experiment_group','specimen_id','procedure_id','operator_or_source','notes'):
        text(data[key],key)
    if data['origin'] not in ('measured','vendor','synthetic'): raise ValueError('Unknown evidence origin')
    if data['partition'] not in ('calibration','held_out','diagnostic'): raise ValueError('Unknown data partition')
    if data['origin']=='synthetic' and data['partition']!='diagnostic':
        raise ValueError('Synthetic data cannot be physical calibration or held-out evidence')
    try: acquired=datetime.fromisoformat(data['acquired_at'])
    except (TypeError,ValueError) as exc: raise ValueError('ISO acquisition timestamp required') from exc
    if acquired.tzinfo is None or acquired.utcoffset() is None: raise ValueError('Acquisition timezone required')
    digest=data['configuration_sha256']
    if not isinstance(digest,str) or len(digest)!=64 or any(c not in '0123456789abcdef' for c in digest):
        raise ValueError('Lowercase SHA256 of tested configuration required')
    times=data['time_s']
    if not isinstance(times,list) or len(times)<2: raise ValueError('At least two sample times required')
    times=[number(t,'sample time',True) for t in times]
    if any(b<=a for a,b in zip(times,times[1:])): raise ValueError('Sample times must strictly increase')
    channels=data['channels']
    if not isinstance(channels,dict) or not channels: raise ValueError('At least one measured channel required')
    for name,channel in channels.items():
        text(name,'channel name')
        exact_keys(channel,('quantity','unit','values','standard_uncertainty','sensor_id','calibration_id','frame','sign_convention'),name)
        if not isinstance(channel['quantity'],str) or channel['quantity'] not in UNITS or channel['unit']!=UNITS[channel['quantity']]:
            raise ValueError(f'{name}: explicit supported SI unit required')
        for key in ('sensor_id','calibration_id','frame','sign_convention'): text(channel[key],f'{name}.{key}')
        uncertainty=number(channel['standard_uncertainty'],f'{name}.uncertainty',True)
        if data['origin']!='synthetic' and uncertainty==0: raise ValueError('Physical measurement uncertainty cannot be asserted zero')
        values=channel['values']
        if not isinstance(values,list) or len(values)!=len(times): raise ValueError('Channel/time sample counts differ')
        for value in values: number(value,name)
    return ImportedRecord(raw,hashlib.sha256(raw).hexdigest(),data['record_id'],data['experiment_group'],
                          data['origin'],data['partition'],len(times),times[0],times[-1])


def import_record(path,configuration_path):
    record=parse_record(Path(path).read_bytes())
    if record.document()['configuration_sha256']!=hashlib.sha256(Path(configuration_path).read_bytes()).hexdigest():
        raise ValueError('Evidence does not match the provided tested configuration')
    return record


def audit_partitions(records):
    """Reject duplicate identities/content and leakage of experiment groups."""
    records=list(records)
    if not records or any(not isinstance(r,ImportedRecord) for r in records): raise ValueError('Imported evidence required')
    if len({r.record_id for r in records})!=len(records): raise ValueError('Duplicate record identity')
    if len({r.sha256 for r in records})!=len(records): raise ValueError('Duplicate evidence bytes')
    groups={}
    for record in records:
        group=groups.setdefault(record.experiment_group,set()); group.add(record.partition)
        if 'held_out' in group and len(group)>1: raise ValueError('Held-out experiment group leaks into another partition')
    return {'records':len(records),'groups':len(groups),
            'declared_physical_held_out_records':sum(r.partition=='held_out' and r.origin!='synthetic' for r in records),
            'scope':'Format and partition audit only; no authenticity, calibration or physical validity claim'}
