"""Import a registered static pose and evaluate it in the moving model at time zero."""
import argparse
from copy import deepcopy
from dataclasses import asdict,fields,is_dataclass,replace
from hashlib import sha256
import json
from math import atan2,dist
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from scripts import loaded_body as body

ROOT,V,b,inputs = body.ROOT,body.V,body.b,body.inputs
rows,span = b.nominal.rows,b.nominal.span
transition = rows.transition
pb = body.packed.balance.pb
OUTPUT = 'project/loaded-start.json'


def hashes():
    return {**body.hashes(),'scripts/loaded_start.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def restore(template,values):
    # A local round trip of the runtime object, not the sealed scenario loader.
    # JSON loses tuple and dataclass types, so recover those from the schema.
    if is_dataclass(template):
        if {f.name for f in fields(template)}!=values.keys():
            raise ValueError('State fields changed')
        return type(template)(**{k:restore(getattr(template,k),v) for k,v in values.items()})
    if isinstance(template,dict):
        return {k:restore(template[k],v) for k,v in values.items()}
    if isinstance(template,(tuple,list)):
        return type(template)(restore(t,v) for t,v in zip(template,values,strict=True))
    return values


def pose(prepared,control,witness):
    dynamic,initial,eyes,meta = prepared
    layer = dynamic.i22b.i21.a5b
    segment = layer.body
    pair = body.pair()
    ql,qu = [V.quat_from_axis_angle((1.,0.,0.),witness[k]) for k in ('lowerPitch','upperPitch')]
    tips = span.posed(dict(ql=ql),pair,witness['angleRad'],witness['depthMm']/1000)
    diff = V.sub(tips[1],tips[0])
    # Keep the centred control's non-body state and line lengths. Derive
    # translation from the given pitch, line constitutive law and wall geometry.
    state = deepcopy(control.state)
    rest = state.projectiles['left'].paid_length_m
    if any(abs(v.paid_length_m-rest)>1e-10 for s in (initial,state) for v in s.projectiles.values()):
        raise ValueError('Changed reference length')
    frame = SimpleNamespace(weight=segment.total_mass_kg*segment.gravity_m_per_s2,
        mid=V.scale(V.add(*tips),.5),span=V.norm(diff),neutral=-atan2(diff[2],diff[1]),
        eye=eyes[0],end=control.initial_lines['left']['attachment'],rest=rest,
        k=layer.cable.stiffness_n_per_m(rest),law=dynamic.i22b)
    pl,loads = pb.support(frame,witness['lowerPitch'])
    joint = V.add(pl,V.rotate(ql,segment.lower_com_to_joint_local_m))
    pu = V.add(joint,V.rotate(qu,segment.joint_to_upper_com_local_m))
    zero = (0.,0.,0.)
    state.body_state_26 = V._pack(pl,ql,zero,zero,pu,qu,zero,zero)
    for side in body.SIDES:
        runtime = state.projectiles[side]
        line = inputs.p.yoke._physical_line_state(layer,eyes,side,state.body_state_26,runtime)
        runtime.last_tension_n = line['tension']
        runtime.last_chord_m = line['chord']
    # A fresh experimental runtime record. No acceptance fields or provenance
    # are inherited from the sealed transition checkpoint.
    codec = inputs.p.yoke.i22c
    checkpoint = dict(absolute_time_s=state.time_s,runtime=inputs.p.yoke._serialize_runtime(state),
                      engineering_input_sha256=meta['input_sha256'],status='ODM_REGISTERED_STATIC_IMPORT',
                      supports=deepcopy(dynamic.checkpoint['supports']),hardware_predictive=False,
                      acceptance_evaluated=False,motion_authorized=False,support_release_authorized=False,
                      summary={f'final_{s}_tension_n':state.projectiles[s].last_tension_n for s in body.SIDES})
    checkpoint['integrity_sha256'] = codec._checkpoint_integrity(checkpoint)
    decoded = json.loads(json.dumps(checkpoint,allow_nan=False))
    if decoded['integrity_sha256']!=codec._checkpoint_integrity(decoded):
        raise ValueError('Runtime integrity')
    changed = replace(dynamic,checkpoint=decoded)
    encoded = json.dumps(asdict(state),allow_nan=False)
    restored = restore(state,json.loads(encoded))
    if restored!=state or inputs.p.yoke._serialize_runtime(restored)!=decoded['runtime']:
        raise ValueError('Runtime round trip')
    return changed,restored,eyes,tips,loads


def make_contact(tips):
    # The original active-wall initializer reacts to the centre of mass.
    # Use the existing two-contact law from the very first force evaluation.
    audit = dict(evaluations=0,maximum_utilization=0.,max_abs_lateral_offset_m=0.,
                 max_abs_yaw_moment_Nm=0.,max_power_difference_W=0.,minimum_normal_N=[float('inf')]*2,
                 loss_evaluations=[0,0],minimum_share=1.,below_share_evaluations=0)
    holder = SimpleNamespace(tips=tips,audit=audit)
    return lambda *args: rows.RowWorld.contact(holder,*args)


def check(base,cfg,control,data,i,mm):
    witness = data[2][i]['attempts']['hip'][data[3]['shifts'].index(mm)]
    props = body.properties(cfg,data,i)
    prepared,scope = body.prepare(base,cfg,data[0],props)
    dynamic,state,eyes,tips,predicted = pose(prepared,control,witness)
    setting = {}
    with scope as calls:
        with patch.object(transition,'_contact_wrenches',make_contact(tips)):
            world = body.world(cfg,dynamic,state,eyes,setting)
        # From this point the unmodified world owns the recovered fixed pair.
        with world._boundary():
            audit = inputs.p.yoke._infinitesimal_audit(dynamic,state,.0001,eyes)
            check = world.physics.evaluate(world.base,world.state,transition._pack(world.state),world.context)
        wall,loads,_ = rows.evaluate_rows(world.base,world.initial_kin,world.tips)
        delta = V.rotate(world.initial_kin['ql'],V.scale(V.sub(V.add(*world.tips),V.add(*body.pair())),.5))
        rate = max(map(abs,check.derivative[:26]))
        speeds = max(V.norm(world.initial_kin[k]) for k in ('com_v','wl','wu'))
        errors = dict(loadN=dist(predicted,loads),share=abs(min(loads)/sum(loads)-witness['share']),
            tipM=max(dist(x,y) for x,y in zip(tips,world.tips,strict=True)),
            wall=rows.wrench_error(wall,check.wall),initialWall=world.audit['initial_wrench_error'],
            state=max(abs(x-y) for x,y in zip(state.body_state_26,world.state.body_state_26,strict=True)),
            pitch=max(abs(2*atan2(world.initial_kin[k][1],world.initial_kin[k][0])-witness[label])
                      for k,label in [('ql','lowerPitch'),('qu','upperPitch')]))
        gates = dict(linear=audit['maximum_initial_segment_linear_acceleration_m_per_s2']<=.05,
                     angular=audit['maximum_initial_segment_angular_acceleration_rad_per_s2']<=.05,
                     joint=audit['initial_joint_position_gap_m']<=1e-7,speed=speeds<=.005,
                     recovered=max(errors.values())<1e-7,derivative=rate<1e-7,
                     positions=abs(delta[1])<1e-10 and abs(delta[2]-mm/1000)<1e-10,
                     contact=min(loads)/sum(loads)>=.1 and not wall.saturated,
                     imported=world.fault=='NONE' and world.runtime_diag_mismatch<1e-7 and world.index==0,
                     tensor=min(calls)>0)
        return dict(roundTrip=True,placedKg=props['placedKg'],depthMm=mm,angleRad=setting['angle_rad'],
                    loadsN=loads,share=min(loads)/sum(loads),speed=speeds,bodyRate=rate,
                    verticalMm=delta[1]*1000,errors=errors,audit=audit,gates=gates,matched=all(gates.values()),
                    tensorCalls=calls,poseHash=b.digest(state.body_state_26),checkpointHash=b.digest(dynamic.checkpoint))


def report():
    before = hashes()
    data = body.records()
    base,cfg,control,summary = body.control()
    print('Centred control matched',flush=True)
    checks = []
    for mm in (15,20):
        for i in (0,1):
            row = check(base,cfg,control,data,i,mm)
            print(mm,i,row['share'],row['bodyRate'],row['gates'],flush=True)
            checks.append(row)
    if before!=hashes():
        raise ValueError('Changed inputs')
    return dict(sources=before,control=summary,checks=checks)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(result,indent=2,allow_nan=False),file=stream)
