"""Source-bound startup supervisor, including sampled guard dwell and phase."""
import hashlib,json,math
from pathlib import Path
from scripts import flux_continuation_contract as cp

contract=cp.base.base.base.contract
FIELDS={'initial_physical','start','reaction','delta0','target_delta','current_target','dt','dt_scale','current_limit','ramp','end','hold_end','quiet_since','release_time','maximum','steps','initial_commands','phase'}


def sources():
    paths=[Path(__file__),*(Path(__file__).with_name(n) for n in ('startup_preload.py','motor_hold_reference.py','run_supported_flux_reference.py','artifact_json.py'))]
    return {**cp.sources(),**{str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}


def finite(v):return type(v) in (int,float) and math.isfinite(v)


def pack(physical,supervisor):
    payload=dict(schema='startup-supervisor-v1',physical=physical,supervisor=supervisor,sources=sources())
    doc=dict(payload=payload,sha256=contract.digest(payload));unpack(contract.canonical(doc));return doc


def unpack(text):
    if not isinstance(text,str) or len(text)>8388608:raise ValueError('Bounded startup session')
    doc=json.loads(text,object_pairs_hook=contract.unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('Finite JSON')))
    if not isinstance(doc,dict) or set(doc)!={'payload','sha256'} or doc['sha256']!=contract.digest(doc['payload']):raise ValueError('Startup session integrity')
    p=doc['payload']
    if not isinstance(p,dict) or set(p)!={'schema','physical','supervisor','sources'} or p['schema']!='startup-supervisor-v1' or p['sources']!=sources():raise ValueError('Exact startup schema and sources')
    m,s,energy,commands,numerics,etol=cp.unpack(contract.canonical(p['physical']));q=p['supervisor']
    if not isinstance(q,dict) or set(q)!=FIELDS:raise ValueError('Complete startup supervisor')
    if any(not finite(q[k]) for k in FIELDS-{'initial_physical','hold_end','quiet_since','release_time','steps','initial_commands','phase'}):raise ValueError('Finite supervisor coefficients')
    if not 0<=q['start']<s.time or not 0<q['dt']<=.0002 or not 0<q['dt_scale']<=1 or not 0<q['current_limit']<=120 or q['ramp']<.05 or q['end']!=q['start']+q['ramp']+.03 or q['maximum']<0:raise ValueError('Consistent startup horizon and bounds')
    if any(type(q[k]) is not int or q[k]<1 for k in ('steps','initial_commands')) or q['steps']+q['initial_commands']!=len(commands):raise ValueError('Complete startup tick history')
    if not isinstance(q['initial_physical'],list) or len(q['initial_physical'])!=len(s.physical) or not all(finite(x) for x in q['initial_physical']):raise ValueError('Complete original physical input')
    for key in ('hold_end','quiet_since','release_time'):
        if q[key] is not None and (not finite(q[key]) or q[key]<q['start']):raise ValueError('Finite phase clocks')
    quiet=q['quiet_since'];release=q['release_time'];hold=q['hold_end']
    if quiet is not None and not q['start']+q['ramp']<=quiet<=s.time:raise ValueError('Dwell belongs to completed preload')
    if release is None:
        if hold is not None or (quiet is not None and s.time-quiet>=.01):raise ValueError('Unreleased startup cannot have completed dwell or hold')
        expected='refused' if s.time==q['end'] else 'preload'
        if s.time>q['end']:raise ValueError('Unreleased horizon exceeded')
    else:
        if quiet is None or release-quiet<.01 or release>s.time or hold!=release+.02 or s.time>hold:raise ValueError('Consistent release dwell and hold horizon')
        expected='complete' if s.time==hold else 'motor_hold'
    if q['phase']!=expected:raise ValueError('Phase disagrees with physical and guard clock')
    clock=q['start']
    for row in commands[q['initial_commands']:]:
        brake=150. if release is None or clock<release else 0.
        if row['time']!=clock or row['clutch_capacity']!=1000. or row['brake_capacity']!=brake or (row['connected'],row['isolated'],row['dump'])!=(True,False,False):raise ValueError('Startup schedule and held command mismatch')
        boundary=q['end'] if release is None or clock<release else hold
        clock+=float(min(q['dt'],boundary-clock))
    if clock!=s.time:raise ValueError('Physical clock disagrees with retained command intervals')
    return m,s,energy,commands,numerics,etol,q
