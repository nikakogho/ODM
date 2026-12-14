"""Assemble the short model's upper tensor and reproduce the centred initialization."""
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import numpy as np
from scripts import packed_results as packed, spatial_start as start

model,inputs,V,b = start.model,start.inputs,start.V,start.b
cargo = packed.balance.pitch.cargo
ROOT,read = model.ROOT,model.read
SIDES = ('left','right')


def hashes():
    modules = [inputs.p.yoke,*[__import__(cls.__module__,fromlist=['_'])
               for cls in b.nominal.SharedWorld.__mro__[:-1]]]
    files = ['scripts/loaded_body.py',packed.OUTPUT]+[Path(m.__file__).relative_to(ROOT).as_posix() for m in modules]
    return {**packed.hashes(),**start.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def records():
    report,layouts = read(packed.OUTPUT),read(packed.layout.OUTPUT)
    if report['sources']!=packed.hashes() or layouts['sources']!=packed.layout.hashes():
        raise ValueError('Changed static reports')
    boxes, = [c['items'] for c in layouts['cases'] if c['name']=='refined']
    trials = [r for r in report['rows'] if r['name']=='refined' and r['location']=='front']
    if not all(r['attempts']['hip'][-1] for r in trials) or report['shifts'][-1]!=20:
        raise ValueError('Missing registered state')
    profile, = [p for p in model.profiles() if p['id']=='short']
    return profile,boxes,trials,report


def properties(cfg,data,index):
    profile,boxes,trials,report = data
    row = trials[index]
    weights = np.array([v['kg'][index] for v in boxes]+[row['missingKg']])
    sizes = np.array([v['mm'] for v in boxes]+[[0]*3])/1000
    # Same hip convention and zero-volume unplaced mass as the static solution.
    shift = np.subtract(profile['hip'],profile['waist'])
    centres = np.array([v['centre'] for v in boxes]+[[0,*report['locations']['front']]])
    mean = np.average(centres,weights=weights,axis=0)
    if (abs(weights.sum()-24)>1e-10 or abs(weights[:-1].sum()-row['placedKg'])>1e-10
        or not np.allclose(mean,[0,row['heightMm'],row['forwardMm']],atol=1e-10,rtol=0)):
        raise ValueError('Changed upper placement')
    offsets = (centres-mean)/1000
    group = model.inertia((offsets.T*weights)@offsets+np.diag(weights@(sizes**2)/12))
    position = (mean+shift)/1000
    person = np.array(cfg['body']['joint_to_upper_com_local_m'])
    unit = np.diag(np.square(cfg['body']['upper_radius_gyration_m']))
    centre,tensor = model.combine(27,person,27*unit,24,position,group)
    return dict(placedKg=row['placedKg'],missingKg=row['missingKg'],groupCentreM=position.tolist(),
                groupTensor=group.tolist(),centreM=centre.tolist(),tensor=tensor.tolist())


def pair():
    points, = [r['summary']['row_audit']['local_tips_m'] for r in
        read('work/contact-rows-v1/summary.json')['rows'] if r['kg']==90 and r['dt_s']==.0005]
    return points


def world(cfg,dynamic,state,eyes,setting):
    case = inputs.p.ascent.Case(cfg['name']+'-none','none',None)
    with patch.object(b.nominal,'register',b.rebalance):
        return b.nominal.SharedWorld(dynamic,case,state,eyes,dt_s=.0005,brake_apply_s=.03,
                                      pair=pair(),setting=setting)


def control():
    source, = [v for v in cargo.matched_controls() if v['kg']==60]
    cfg = cargo.configuration(60)
    base = start.reference()
    dynamic,state,eyes,report = inputs.prepare(*base,cfg)
    if b.digest(report)!=source['initialization'] or not report['ready']:
        raise ValueError('Centred initialization changed')
    setting = {}
    reference = world(cfg,dynamic,state,eyes,setting)
    if b.digest(setting)!=source['settingHash'] or reference.fault!='NONE':
        raise ValueError('Control contact changed')
    return base,cfg,reference,dict(**source,ready=True,share=setting['share'],
                                  wrenchError=reference.audit['initial_wrench_error'])


def prepare(base,cfg,profile,props):
    centre,matrix = np.array(props['centreM']),np.array(props['tensor'])
    with patch.object(model,'uniform',return_value=(centre,matrix)):
        prepared,_ = model.shifted(*base,cfg,profile,'hip')
    dynamic,initial,eyes,meta = prepared
    body = dynamic.i22b.i21.a5b.body
    if (body.lower_mass_kg,body.upper_mass_kg)!=(49,51):
        raise ValueError('Changed segment masses')
    meta['inertia_model'] = 'Full upper tensor, 27 kg person segment, 24 kg cargo including point remainder'
    meta['input_sha256'] = b.digest([meta,props])
    return prepared,model.tensor_scope(body.upper_inertia_local_kg_m2,matrix)
