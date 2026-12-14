"""Rebuild centred starts and record the fixed support geometry for a static comparison."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from hashlib import sha256
import json
import math
import multiprocessing as mp
from pathlib import Path
from unittest.mock import patch

from scripts import spatial_report as old

start = old.start
m = old.model
V,b = m.V,m.b
ROOT = m.ROOT
PEOPLE = tuple(range(60,121,10))
PRIOR = 'project/spatial-start.json'


def hashes():
    paths = ['scripts/posture_controls.py',PRIOR,b.tilt_replay.CHECKPOINT,b.tilt_replay.ASCENT,
             'work/contact-rows-v1/summary.json',
             'simulation/src/odm_sim/stage10b_guides_terminations_capstan_storage.py']
    return {**old.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in paths}}


def control(kg):
    pair, = [r['summary']['row_audit']['local_tips_m'] for r in
             m.read('work/contact-rows-v1/summary.json')['rows'] if r['kg']==90 and r['dt_s']==.0005]
    prior = m.read(PRIOR)
    if prior['pairHash']!=b.digest(pair) or prior['sources']!=old.hashes():
        raise ValueError('Changed archive')
    cfg = m.configuration(kg)
    dynamic,state,eyes,report = m.inputs.prepare(*start.BASE,cfg)
    if not report['ready']:
        raise ValueError('Unsettled reference')
    base = dynamic.i22b.i21.a5b
    section = base.body
    kin = V._kinematics(section,state.body_state_26)
    settings = {}
    case = m.inputs.p.ascent.Case(cfg['name']+'-none','none',None)
    with patch.object(b.nominal,'register',b.rebalance):
        world = b.nominal.SharedWorld(dynamic,case,state,eyes,dt_s=.0005,brake_apply_s=.03,
                                      pair=pair,setting=settings)
    init,fit = b.digest(report),b.digest(settings)
    previous = [r for r in prior['rows'] if r['kg']==kg and r['origin']=='control']
    if previous and (len(previous)!=1 or previous[0]['initialization']!=init or previous[0]['settingHash']!=fit):
        raise ValueError('Changed centred control')
    line = []
    for side in ('left','right'):
        runtime = state.projectiles[side]
        end = m.inputs.p.yoke._physical_line_state(base,eyes,side,state.body_state_26,runtime)
        paid = runtime.paid_length_m
        line.append(dict(end=end['attachment'],eye=end['fairlead'],paid=paid,
                         stiffness=base.cable.stiffness_n_per_m(paid),force=end['tension']))
    for key in ('eye','end'):
        x,y,z = line[0][key]
        if math.dist((-x,y,z),line[1][key])>1e-8:
            raise ValueError('Asymmetric geometry')
    if any(abs(line[0][k]-line[1][k])>1e-7 for k in ('paid','stiffness','force')):
        raise ValueError('Asymmetric control')
    if any(abs(q)>1e-8 for key in ('ql','qu') for q in kin[key][2:]):
        raise ValueError('Nonplanar control')
    return dict(kg=kg,configuration=b.digest(cfg),initialization=init,settingHash=fit,
                reproduced=bool(previous),lowerKg=section.lower_mass_kg,upperKg=section.upper_mass_kg,
                pitchRad=[2*math.atan2(kin[key][1],kin[key][0]) for key in ('ql','qu')],
                lower=kin['pl'],gravity=section.gravity_m_per_s2,eye=eyes[0],line=line[0],
                tips=world.tips,setting=settings,joint=section.lower_com_to_joint_local_m,
                jointLaw=[getattr(section,k)[0] for k in ('joint_stiffness_local_n_m_per_rad',
                    'joint_limit_local_rad','joint_limit_stiffness_local_n_m_per_rad')])


def report():
    before = hashes()
    results = {}
    with ProcessPoolExecutor(max_workers=7,initializer=start.setup,mp_context=mp.get_context('spawn')) as pool:
        jobs = {pool.submit(control,k):k for k in PEOPLE}
        for future in as_completed(jobs,timeout=1800):
            kg = jobs[future]
            try:
                results[kg] = future.result()
            except Exception as error:
                results[kg] = dict(kg=kg,error=f'{type(error).__name__}: {error}')
            print(kg,results[kg].get('error','complete'),flush=True)
    if before!=hashes():
        raise ValueError('Sources changed')
    return dict(sources=before,rows=[results[kg] for kg in PEOPLE])


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh destination')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(result,allow_nan=False,indent=2),file=stream)
