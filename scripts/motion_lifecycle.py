"""Joined supported motion -> brake handover -> startup, with exact phase restart.

Provisional translating reference, not launcher/3D/hardware qualification.
"""
import hashlib,json,math
from pathlib import Path
from scripts import body_retrieval_reference as motion,body_motion_restart as motion_session
from scripts import motion_brake_handover as handover,handover_session
from scripts import startup_preload as startup,startup_session,artifact_json

contract=motion_session.contract
CONFIG={'duration','stop_at','dt','tolerance','phase_step_scale','cycles','observation_mode'}


def sources():
    return {**motion_session.sources(),**handover_session.sources(),**startup_session.sources(),str(Path(__file__).resolve()):hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}


def finite(v):return type(v) in (int,float) and math.isfinite(v)


def config_check(c):
    if not isinstance(c,dict) or set(c)!=CONFIG:raise ValueError('Complete lifecycle configuration')
    if any(not finite(c[k]) for k in ('duration','stop_at','dt','tolerance','phase_step_scale')) or not .5<=c['duration']<=.8 or not .2<=c['stop_at']<=c['duration']-.2 or c['dt'] not in (.0001,.0002) or not 1e-12<=c['tolerance']<=1e-3 or not 0<c['phase_step_scale']<=1:raise ValueError('Supported bounded lifecycle settings')
    if type(c['cycles']) is not int or c['cycles'] not in (1,2) or c['observation_mode'] not in ('exact','missing'):raise ValueError('Explicit cycle count and observation policy')
    # The physical checkpoint preserves at most 10,000 commands. Even the
    # motion-only lower bound (plus one command in each required later phase)
    # must fit before starting an expensive lifecycle. This is a necessary
    # preflight, not a promise that arbitrarily small phase steps will fit.
    if c['cycles']*(math.ceil(c['duration']/c['dt'])+2)>10000:
        raise ValueError('Lifecycle minimum command count exceeds checkpoint history capacity')


def child_state(child):
    if not isinstance(child,dict) or set(child)!={'payload','sha256'} or not isinstance(child['payload'],dict):raise ValueError('Complete child session required')
    schema=child['payload']['schema']
    if schema=='powered-motion-session-v2':kind='motion';result=motion_session.unpack(contract.canonical(child))
    elif schema=='brake-handover-session-v1':kind='handover';result=handover_session.unpack(contract.canonical(child))
    elif schema=='startup-supervisor-v1':kind='startup';result=startup_session.unpack(contract.canonical(child))
    else:raise ValueError('Known child controller session required')
    return kind,result


def window_update(previous,rows,now):
    keys=('time','body_vertical_speed','payout_speed')
    combined=[*previous,*[{k:r[k] for k in keys} for r in rows]]
    return [r for r in combined if r['time']>=now-.1002-1e-12]


def phase_for(kind,state,q,c,cycle):
    if kind=='motion':return 'handover_pending' if state.time==q['origin_time']+q['duration'] else 'motion'
    if q['phase']=='refused':return 'refused'
    if kind=='handover':return 'startup_pending' if q['phase']=='complete' else 'handover'
    if q['phase']=='complete':return 'complete' if cycle==c['cycles'] else 'motion_pending'
    return 'startup'


def pack(child,c,cycle,window,transitions,maximum):
    kind,values=child_state(child);q=values[6]
    payload=dict(schema='supported-lifecycle-v1',config=c,cycle=cycle,phase=phase_for(kind,values[1],q,c,cycle),child=child,window=window,transitions=transitions,maximum=float(maximum),sources=sources())
    doc=dict(payload=payload,sha256=contract.digest(payload));unpack(contract.canonical(doc));return doc


def unpack(text):
    if not isinstance(text,str) or len(text)>16777216:raise ValueError('Bounded lifecycle JSON')
    doc=json.loads(text,object_pairs_hook=contract.unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('Finite lifecycle JSON')))
    if not isinstance(doc,dict) or set(doc)!={'payload','sha256'} or doc['sha256']!=contract.digest(doc['payload']):raise ValueError('Lifecycle integrity')
    p=doc['payload']
    if not isinstance(p,dict) or set(p)!={'schema','config','cycle','phase','child','window','transitions','maximum','sources'} or p['schema']!='supported-lifecycle-v1' or p['sources']!=sources():raise ValueError('Exact lifecycle schema and sources')
    c=p['config'];config_check(c)
    if type(p['cycle']) is not int or not 1<=p['cycle']<=c['cycles'] or not finite(p['maximum']) or p['maximum']<0:raise ValueError('Bounded cycle and persistent error ledger')
    kind,values=child_state(p['child']);m,s,energy,commands,numerics,etol,q=values[:7]
    if p['phase']!=phase_for(kind,s,q,c,p['cycle']):raise ValueError('Parent and child phase disagree')
    if numerics!={'method':'Radau','tolerance':c['tolerance']} or etol!=1e-12:raise ValueError('One lifecycle numerical policy')
    if kind=='motion' and any(q[k]!=c[k] for k in ('duration','dt','stop_at')):raise ValueError('Motion policy differs from lifecycle')
    if kind in ('handover','startup') and q['dt_scale']!=c['phase_step_scale']:raise ValueError('Phase timestep differs from lifecycle')
    if kind=='handover' and q['observation_mode']!=c['observation_mode']:raise ValueError('Observation policy differs from lifecycle')
    window=p['window']
    if not isinstance(window,list) or len(window)>1100:raise ValueError('Bounded recent observation window')
    if kind=='motion':
        previous=-1.
        if not window:raise ValueError('Motion observation history required')
        for row in window:
            if not isinstance(row,dict) or set(row)!={'time','body_vertical_speed','payout_speed'} or not all(finite(x) for x in row.values()) or not previous<row['time']<=s.time or row['time']<q['origin_time'] or row['time']<s.time-.1002-1e-12:raise ValueError('Ordered finite recent physical observations')
            if previous>=0 and row['time']-previous>c['dt']+1e-12:raise ValueError('Observation gap')
            previous=row['time']
        if previous!=s.time or window[-1]['body_vertical_speed']!=s.physical[4] or window[-1]['payout_speed']!=s.physical[7]:raise ValueError('Observation endpoint must match physical state')
    elif window:raise ValueError('Consumed motion window must not masquerade as new observations')
    receipts=p['transitions'];count=(p['cycle']-1)*3+{'motion':0,'handover':1,'startup':2}[kind]
    if not isinstance(receipts,list) or len(receipts)!=count:raise ValueError('Complete phase transition receipts')
    previous=-1.
    for i,r in enumerate(receipts):
        pair=(('motion','handover'),('handover','startup'),('startup','motion'))[i%3]
        if not isinstance(r,dict) or set(r)!={'from','to','time','input_physical_sha256','initial_physical_sha256','energy_reference','quiet_window_sha256'} or (r['from'],r['to'])!=pair or not finite(r['time']) or not previous<r['time']<s.time or r['energy_reference']!=energy:raise ValueError('Chronological energy-preserving phase receipts')
        for key in ('input_physical_sha256','initial_physical_sha256','quiet_window_sha256'):
            if type(r[key]) is not str or len(r[key])!=64 or any(ch not in '0123456789abcdef' for ch in r[key]):raise ValueError('Typed transition digest')
        if r['input_physical_sha256']!=r['initial_physical_sha256']:raise ValueError('Physical state changed at phase entry')
        previous=r['time']
    origin=q['origin_time'] if kind=='motion' else q['start']
    if origin!=(0. if not receipts else receipts[-1]['time']):raise ValueError('Phase-local origin disagrees with transition')
    child_max=values[7] if kind=='motion' else q['maximum']
    if p['maximum']<child_max:raise ValueError('Lifecycle cannot discard previous energy error')
    return p,kind,values


def begin(*,duration=.7,stop_at=.3,dt=.0002,tolerance=1e-8,phase_step_scale=1.,cycles=1,observation_mode='exact',steps=1,progress=None):
    c=dict(duration=duration,stop_at=stop_at,dt=dt,tolerance=tolerance,phase_step_scale=phase_step_scale,cycles=cycles,observation_mode=observation_mode);config_check(c);check_steps(steps)
    result=motion.run(duration=duration,stop_at=stop_at,dt=dt,tolerance=tolerance,pause_at=min(steps*dt,duration),progress=progress)
    now=motion_session.unpack(contract.canonical(result['session']))[1].time
    snapshot=pack(result['session'],c,1,window_update([],result['trace'],now),[],result['max_energy_error'])
    return dict(snapshot=snapshot,trace=[dict(r,phase='motion',cycle=1) for r in result['trace']])


def check_steps(steps):
    if type(steps) is not int or not 1<=steps<=9000:raise ValueError('Bounded completed-command chunk')


def advance(text,*,steps=1,progress=None):
    check_steps(steps);p,kind,values=unpack(text);m,s,energy,commands,numerics,etol,q=values[:7];c=p['config'];phase=p['phase'];cycle=p['cycle'];receipts=list(p['transitions']);window=p['window'];entry=False
    if phase in ('complete','refused'):raise ValueError('Terminal lifecycle cannot advance')
    physical=p['child']['payload']['physical'];kwargs=dict(duration=c['duration'],stop_at=c['stop_at'],dt=c['dt']);previous_kind=kind
    if phase=='motion':
        tick=len(commands)-q['initial_commands'];result=motion.run(**kwargs,tolerance=c['tolerance'],resume=contract.canonical(p['child']),pause_at=min((tick+steps)*c['dt'],c['duration']),progress=progress)
    elif phase=='handover_pending':
        result=handover.run(dict(checkpoint=physical,trace=window),dt_scale=c['phase_step_scale'],observation_mode=c['observation_mode'],pause_after_steps=steps,progress=progress);kind='handover';entry=True
    elif phase=='handover':
        result=handover.run(resume=contract.canonical(p['child']),dt_scale=c['phase_step_scale'],observation_mode=c['observation_mode'],pause_after_steps=steps,progress=progress)
    elif phase=='startup_pending':
        result=startup.run(dict(checkpoint=physical),dt_scale=c['phase_step_scale'],pause_after_steps=steps,progress=progress);kind='startup';entry=True
    elif phase=='startup':
        result=startup.run(resume=contract.canonical(p['child']),dt_scale=c['phase_step_scale'],pause_after_steps=steps,progress=progress)
    else:
        result=motion.begin_from_checkpoint(physical,**kwargs,pause_at=min(steps*c['dt'],c['duration']),progress=progress);kind='motion';entry=True;cycle+=1
    if entry:
        before=contract.digest(artifact_json.normalize(s.physical));after=contract.digest(artifact_json.normalize(result['initial_physical']))
        if before!=after:raise ValueError('Phase transition reset physical state')
        receipts.append(dict(**{'from':previous_kind,'to':kind},time=s.time,input_physical_sha256=before,initial_physical_sha256=after,energy_reference=energy,quiet_window_sha256=contract.digest(window)))
    now=child_state(result['session'])[1][1].time
    window=window_update(window if not entry else [],result['trace'],now) if kind=='motion' else []
    snapshot=pack(result['session'],c,cycle,window,receipts,max(p['maximum'],result['max_energy_error']))
    return dict(snapshot=snapshot,trace=[dict(r,phase=kind,cycle=cycle) for r in result['trace']])
