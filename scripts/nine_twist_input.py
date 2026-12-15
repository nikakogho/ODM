"""Reconstruct a centered 12 s hold from the synchronized #630 trace, without integration.

Coordinates are lateral, up, wallward in metres from the eye midpoint.
Wall depth comes from the recorded total assuming zero damping. Compare the
weaker row and the cable spring separately, retaining both residuals.
"""
import json
from hashlib import sha256
from math import acos, atan2, cos, dist, hypot, sin
from pathlib import Path

from scripts.nine_lateral_split import read, require, FIXTURE
from simulation.src.odm_sim.stage12a2_energy_ports import cable_energy_port

INPUTS = ('project/nine-region-motion.json','project/posture-path.json',
          'project/nine-lateral-split.json','project/nine-pull.json','project/entry-inputs.json',
          FIXTURE,'simulation/scenarios/integration_i2_supported_transition_3d.json')


def rot(v,a):
    y,z = v[-2:]
    return [cos(a)*y-sin(a)*z,sin(a)*y+cos(a)*z]


def diff(a,b):
    return [x-y for x,y in zip(a,b,strict=True)]


def load(root,shape,dt):
    ref, = [r for r in read(INPUTS[0])['rows'] if (r['shape'],r['dt'])==(shape,dt)]
    kg,trial = ref['kg'],ref['trial']
    tag = str(round(1e6*dt))
    path = Path(root)/shape/tag/str(kg)
    def checked(kind,digest):
        raw = (path/f'{kind}-{tag}.json').read_bytes()
        require(sha256(raw).hexdigest()==digest,'Changed '+kind+' recording')
        return json.loads(raw)
    data = checked('revised',trial['rawHash'])
    floorHash = trial['landing']['floorHash']
    point = checked('floor',floorHash)[0]
    hold = data['ascent']['trace'][-1]
    i = round(12/dt)
    b = data['body']
    require(b==trial['body'] and data['dt']==dt and point[:3]==[i,'free',0.]
            and hold['s']==12 and hold['gapMm']==point[6] and hold['pullN']==point[8]
            and hold['wallN']==point[5] and hold['weakN']>0 and trial['summary']['endS']==24
            and 0<point[11]<trial['availableEachM']==5
            and abs(point[11]-(ref['static']['start']['paidMm']-hold['actualMm'])/1000)<1e-10,
            'Wrong hold')
    m, = [r['model'] for r in read(INPUTS[1])['cases'] if (r['kg'],r['profile'])==(kg,shape)]
    arms = read(INPUTS[2])
    width = read(FIXTURE)['roller_half_width_m']
    cap = read(INPUTS[-1])['wall_contact']['normal_capacity']['value']/4
    k = m['stiffness']/2
    require(arms['wallHalfM']==width and k==3750 and cap==1500
            and abs(b['totalKg']-b['lowerKg']-b['upperKg'])<1e-9
            and abs(b['totalKg']*m['gravity']-data['result']['trip']['weightN'])<1e-8,
            'Changed wall or mass')
    # Eyes and wall tips translate with the lower COM during every mass
    # transfer. Their offsets from the joint stay fixed after the 80 mm shift.
    eye = diff(m['eye'],m['lower'])
    eye[1] -= read(INPUTS[3])['shiftMm']/1000
    tips = [diff(p,m['lower']) for p in m['tips']]
    alpha = -data['rotationRad'][i]
    frac = b['upperKg']/b['totalKg']
    y0 = rot(b['lowerCentre'],m['flat'])
    u0 = rot(b['upperCentre'],m['flat']+alpha)
    centre = [frac*u-(1-frac)*v for u,v in zip(u0,y0)]
    height = point[9]-point[6]/1000
    # Enumerate both roots per sole edge, then require agreement with
    # the other edge and both measured wall-row loads.
    choices = []
    for edge in m['sole']:
        y,z = diff(centre,edge)
        if height>hypot(y,z):
            continue
        for sign in (-1,1):
            a = -atan2(z,y)+sign*acos(height/hypot(y,z))
            if abs(max(rot(diff(centre,p),a)[0] for p in m['sole'])-height)>1e-9:
                continue
            t = a+m['flat']
            rows = [rot(p,t) for p in tips]
            plane = sum(p[1] for p in rows)/2-point[5]/(4*k)
            weak = 2*k*(min(p[1] for p in rows)-plane)
            if 0<weak and point[5]-weak<2*cap and abs(weak-hold['weakN'])<.01:
                choices.append((a,t,rows,plane,weak))
    require(len(choices)==1,'Ambiguous hold '+str(choices))
    a,t,rows,plane,weak = choices[0]
    offset = rot(eye,t)
    joint = [0.,-offset[0],-offset[1]]
    com = [0.,*diff(rot(centre,a),offset)]
    eyes = [[s*arms['eyeHalfM'],0.,0.] for s in (-1,1)]
    wallZ = plane-offset[1]
    origin = [point[9]-com[1],m['wall']-wallZ]
    anchors = [[s*arms['anchorHalfM'],*diff(m['anchor'],origin)] for s in (-1,1)]
    points = [[s*width,*diff(p,offset)] for p in rows for s in (-1,1)]
    c = read(INPUTS[4])['endpoints'][str(kg)]['cable']
    paid = point[11]
    line = cable_energy_port(paid,dist(eyes[0],anchors[0]),0.,0.,c['ea_n'],
                             c['termination_stiffness_n_per_m'],c['damping_n_s_per_m'],
                             c['termination_damping_n_s_per_m'])
    require(abs(line['tension_n']-point[8])<.1,'Different paid-length spring')
    return dict(shape=shape,kg=kg,dt=dt,rawHash=trial['rawHash'],floorHash=floorHash,
                eyes=eyes,anchors=anchors,tips=points,com=com,joint=joint,
                upperArm=[0.,*rot(b['upperCentre'],t+alpha)],upperMass=b['upperKg'],
                spring=m['spring'],jointDeltaRad=alpha,totalKg=b['totalKg'],gravity=m['gravity'],
                wallZ=wallZ,wallK=k,wallCap=cap,lineK=line['stiffness_n_per_m'],paidM=paid,
                wallN=point[5],pullN=point[8],weakRowN=hold['weakN'],weakErrorN=weak-hold['weakN'],
                springErrorN=line['tension_n']-point[8],lowerRad=t)
