"""Check whether a moving centre of mass alone caused loss of the virtual starting contact."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from hashlib import sha256
import json
import multiprocessing as mp
from pathlib import Path
from unittest.mock import patch

from scripts import spatial_start as start

model,V = start.model,start.V
transition = model.b.nominal.rows.transition
NORMAL = transition._wall_normal
SHIFT = model.shifted
PLAN = dict(**{**start.PLAN,'cases':16},modes=['fixedGeometry','inertiaOnly'],
            stop='Restore original wall reference in every pose. Test inertia alone at 120 kg. No ascent.')


def hashes():
    return {**start.hashes(),'scripts/spatial_wall.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def reference_kin(kin,offset):
    # Reconstruct where the centred control COM would be in the current articulated pose.
    arm = V.rotate(kin['qu'],offset)
    velocity = V.cross(kin['wu'],arm)
    return dict(com=V.sub(kin['com'],arm),com_v=V.sub(kin['com_v'],velocity))


def grid():
    return [(*key,mode) for key in start.grid() if key[1]!='control' for mode in PLAN['modes']
            if key[0]==120 or mode=='fixedGeometry']


def name(key):
    return key[-1]+'-'+start.name(key[:3])


def run_one(key,pair,profile):
    mode = key[-1]
    log = dict(mode=mode,calls=0,unloaded=0,capped=0)
    def adapt(d,x,eyes,cfg,profile,origin):
        prepared,matrix = SHIFT(d,x,eyes,cfg,profile,origin)
        dynamic,initial,fit,meta = prepared
        scenario = dynamic.i22b
        body = scenario.i21.a5b.body
        delta = V.sub(body.joint_to_upper_com_local_m,cfg['body']['joint_to_upper_com_local_m'])
        log['offset'] = V.scale(delta,body.upper_mass_kg/body.total_mass_kg)
        k = V._kinematics(body,initial.body_state_26)
        reference = reference_kin(k,log['offset'])
        log['initialDepthMm'] = [(z+scenario.wall_standoff_m-scenario.wall_plane_z_m)*1000
                                 for z in (k['com'][2],reference['com'][2])]
        if V.norm(V.sub(reference['com'],cfg['geometry']['initial_com_world_m']))>1e-11:
            raise ValueError('Starting reference changed')
        if mode=='inertiaOnly':
            from copy import deepcopy
            new = deepcopy(cfg)
            import numpy as np
            new['body']['upper_radius_gyration_m'] = np.sqrt(np.diag(matrix)/body.upper_mass_kg).tolist()
            D,X,E,M = start.inputs.adapt(d,x,eyes,new)
            M.update(inertia_model='Diagnostic only, updated inertia without displacement',
                     upperTensor=matrix.tolist(),profile=profile['id'],origin=origin)
            M['input_sha256'] = model.b.digest([new,M])
            log['offset'] = (0.,0.,0.)
            return (D,X,E,M),matrix
        return prepared,matrix

    def normal(s,kin,enabled):
        if not enabled:
            raise ValueError('Unexpected wall regime')
        force,depth = NORMAL(s,reference_kin(kin,log['offset']),enabled)
        log['calls'] += 1
        log['unloaded'] += int(force<=0)
        log['capped'] += int(force>=s.wall_capacity_n)
        return force,depth

    with patch.object(transition,'_wall_normal',normal),patch.object(model,'shifted',adapt):
        result = start.collect(key[:3],pair,profile)
    result.update(wall=log)
    return result


def run(folder):
    before = hashes()
    profile, = [p for p in model.profiles() if p['id']==PLAN['profile']]
    _,pair,_,_,_ = model.jobs.primary.sources()
    if len(set(map(name,grid())))!=PLAN['cases']:
        raise ValueError('Wrong grid')
    folder.mkdir(parents=True,exist_ok=False)
    metadata = dict(plan=PLAN,sources=before,profile=profile,pair=model.b.digest(pair))
    (folder/'inputs.json').write_text(json.dumps(metadata),encoding='utf-8')
    with ProcessPoolExecutor(max_workers=8,initializer=start.setup,mp_context=mp.get_context('spawn')) as pool:
        pending = {pool.submit(run_one,key,pair,profile):key for key in grid()}
        for future in as_completed(pending,timeout=1800):
            key = pending[future]
            out = future.result()
            with (folder/name(key)).open('x',encoding='utf-8',newline='\n') as stream:
                print(json.dumps(out,allow_nan=False,indent=2),file=stream)
            print(key,out['error'],out.get('ready'),out['wall']['calls'],flush=True)
    if before!=hashes():
        raise ValueError('Changed sources')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    run(parser.parse_args().folder)
