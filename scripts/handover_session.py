"""Source-bound brake application/unload/disconnect/hold supervisor."""
import hashlib,json,math
from pathlib import Path
from scripts import flux_continuation_contract as cp,transfer_observation_guard as guard

contract=cp.base.base.base.contract
FIELDS={'start','initial_physical','initial_commands','steps','dt','dt_scale','maximum','phase','unload_start','delta0','current0','guard','last_observation','release_time','hold_end','observation_mode'}


def sources():
    paths=[Path(__file__),*(Path(__file__).with_name(n) for n in ('motion_brake_handover.py','unload_controller_reference.py','transfer_observation_guard.py','motor_hold_reference.py','run_supported_flux_reference.py','artifact_json.py'))]
    return {**cp.sources(),**{str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}


def finite(v):return type(v) in (int,float) and math.isfinite(v)


def pack(physical,supervisor):
    payload=dict(schema='brake-handover-session-v1',physical=physical,supervisor=supervisor,sources=sources())
    doc=dict(payload=payload,sha256=contract.digest(payload));unpack(contract.canonical(doc));return doc


def unpack(text):
    if not isinstance(text,str) or len(text)>8388608:raise ValueError('Bounded handover session')
    doc=json.loads(text,object_pairs_hook=contract.unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('Finite session JSON')))
    if not isinstance(doc,dict) or set(doc)!={'payload','sha256'} or doc['sha256']!=contract.digest(doc['payload']):raise ValueError('Handover session integrity')
    p=doc['payload']
    if not isinstance(p,dict) or set(p)!={'schema','physical','supervisor','sources'} or p['schema']!='brake-handover-session-v1' or p['sources']!=sources():raise ValueError('Exact handover source/schema contract')
    m,s,energy,commands,numerics,etol=cp.unpack(contract.canonical(p['physical']));q=p['supervisor']
    if not isinstance(q,dict) or set(q)!=FIELDS:raise ValueError('Complete handover supervisor')
    if any(not finite(q[k]) for k in ('start','dt','dt_scale','maximum','unload_start','delta0','current0')) or not 0<=q['start']<s.time or not 0<q['dt_scale']<=1 or q['maximum']<0 or q['current0']==0:raise ValueError('Finite bounded handover policy')
    natural=math.sqrt(m.gear.mesh_stiffness/(m.gear.ratio**2*m.gear.circuit.inertia))
    if q['dt']!=float(q['dt_scale']*min(.001,1/(20*natural))) or q['unload_start']!=q['start']+.001:raise ValueError('Derived controller grid and phase origin')
    if any(type(q[k]) is not int or q[k]<1 for k in ('steps','initial_commands')) or q['steps']+q['initial_commands']!=len(commands):raise ValueError('Complete interval history')
    if not isinstance(q['initial_physical'],list) or len(q['initial_physical'])!=len(s.physical) or not all(finite(x) for x in q['initial_physical']):raise ValueError('Original physical input required')
    if q['observation_mode'] not in ('exact','missing') or not isinstance(q['guard'],dict) or set(q['guard'])!=set(guard.State.__dataclass_fields__):raise ValueError('Explicit observation and guard state')
    gs=guard.State(**q['guard']);release=q['release_time'];hold=q['hold_end']
    if q['last_observation'] is not None:
        obs=q['last_observation']
        if not isinstance(obs,dict) or set(obs)!=set(guard.Observation.__dataclass_fields__):raise ValueError('Complete saved observation')
        observation=guard.Observation(**obs)
        if q['observation_mode']!='exact' or observation.sampled_at!=gs.last_sample or observation.sampled_at!=gs.time:raise ValueError('Observation and guard clock mismatch')
    elif gs.last_sample is not None:raise ValueError('Missing saved latest observation')
    for value in (release,hold):
        if value is not None and (not finite(value) or value<q['unload_start']):raise ValueError('Finite release and hold clocks')
    if release is None:
        if hold is not None or (gs.quiet_since is not None and gs.time-gs.quiet_since>=guard.Parameters().dwell):raise ValueError('Unreleased guard cannot have completed dwell')
        expected='refused' if s.time-q['unload_start']>=.2 else 'unload'
        if s.time-q['unload_start']>=.2+q['dt']:raise ValueError('Unload deadline overrun')
        expected_guard_time=0. if q['steps']==1 else s.time
    else:
        if hold!=release+.02 or not release<=s.time<=hold or gs.quiet_since is None or release-gs.quiet_since<guard.Parameters().dwell:raise ValueError('Release requires retained guard dwell')
        expected='complete' if s.time==hold else 'brake_hold';expected_guard_time=release
    if q['phase']!=expected or gs.time!=expected_guard_time:raise ValueError('Phase or guard clock disagrees with physics')
    if gs.quiet_since is not None and gs.quiet_since<=q['unload_start']:raise ValueError('Quiet dwell cannot precede unloading samples')
    clock=q['start']
    for index,row in enumerate(commands[q['initial_commands']:]):
        disconnected=release is not None and clock>=release
        if row['time']!=clock or row['clutch_capacity']!=(0. if disconnected else 1000.) or row['brake_capacity']!=150. or (row['connected'],row['isolated'],row['dump'])!=(True,False,False):raise ValueError('Phase and retained command schedule disagree')
        if disconnected and row['duty']!=0.:raise ValueError('Disconnected hold must retain zero duty')
        duration=.001 if index==0 else min(.0002,hold-clock) if disconnected else q['dt']
        clock+=duration
    if clock!=s.time:raise ValueError('Physical clock disagrees with completed intervals')
    return m,s,energy,commands,numerics,etol,q
