"""Prescribed equal-payout descent using the native 3D articulated suspension."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from numba import njit

from scripts import nine_hold_decay as hold

ROOT,read,require = hold.ROOT,hold.read,hold.require
flex = hold.flex
SOURCE = 'project/nine-descent-input.json'
OUTPUT = 'project/nine-descent-replay.json'
COLUMNS = ['paidM','speedMS','lowerY','lowerZ','lowerRad','upperRad',
           'vY','vZ','lowerRate','upperRate','wallN','weakN','pullN','floorN','gapM','comY']


def setup(row):
    f = row['frozen']
    kg,dt = row['kg'],row['dt']
    case, = [c for c in row['cases'] if c['momentKgMm']==0]
    y,properties = hold.setup(row,case)
    p = hold.pack(properties)
    origin = np.asarray(f['originM'])
    top, = [r['samples']['top'] for r in read(flex.STATES)['rows']
            if (r['kg'],r['dt'])==(kg,dt)]
    height,depth,a,b = top['q']
    vy,vz,wl,wu = top['v']
    require(top['floorN']==0. and top['paidM']==p.paidM and top['tick']==round(12/dt),
            'Wrong starting sample')
    y[3:7] = flex.orientation([a,0.,0.])
    y[7:11] = flex.orientation([b,0.,0.])
    y[14:17],y[17:20] = [wl,0.,0.],[wu,0.,0.]
    arm = flex.rx(a)@p.rL
    y[:3] = np.array([0.,height,depth])-arm-origin
    y[11:14] = np.array([0.,vy,vz])-np.cross(y[14:17],arm)
    model, = [r['model'] for r in read('project/posture-path.json')['cases']
              if (r['kg'],r['profile'])==(kg,row['shape'])]
    sole = np.array([[0.,*v] for v in model['sole']])@flex.rx(model['flat'])
    c = read('project/entry-inputs.json')['endpoints'][str(kg)]['cable']
    props = np.array([c[k] for k in ('ea_n','termination_stiffness_n_per_m',
                                     'damping_n_s_per_m','termination_damping_n_s_per_m')])
    return y,p,origin,sole,props


@njit
def variable(y,p,props,paid,speed):
    # At fixed sign and positive extension, shifting the spring reference
    # by c * payout_rate / k gives exactly the required line tension.
    ea,term,cable_c,term_c = props
    k = 1./(paid/ea+1./term)
    c = k*k*(cable_c*(paid/ea)**2+term_c/term**2)
    target = paid+c*speed/k
    temp = hold.PARAMS(p.mL,p.mU,p.g,p.rL,p.rU,p.IL,p.IU,p.eyes,p.tips,p.anchors,
                       p.wallZ,target,k,c,p.wallK,p.wallC,p.wallCap,p.drag,p.halfW,p.halfH)
    dy,obs = hold.rhs(y,temp)
    # Replace the shifted spring's bookkeeping with the true extension
    # and relative speed. These are instantaneous energies/loss rates only.
    L = hold.rotate(y[3:7])
    actual = 0.
    for i in range(2):
        arm = L@p.eyes[i]
        d = p.anchors[i]-y[:3]-arm
        span = np.sqrt(d@d)
        rate = -d@(y[11:14]+hold.cross(y[14:17],arm))/span-speed
        extension = span-paid
        if min(extension,span-target)<=0.:
            obs[2] = 0.
        obs[0] += .5*k*(extension**2-(span-target)**2)
        tension = max(0.,k*extension+c*rate)
        actual += (tension-k*extension)*rate
    obs[1] += actual-obs[8]
    obs[8] = actual
    return dy,obs


@njit
def clearance(y,origin,sole):
    L = hold.rotate(y[3:7])
    return y[1]+origin[1]+min(L[1]@sole[0],L[1]@sole[1])


@njit
def advance_quat(q,w,dt):
    step = np.sqrt(w@w)*dt
    r = np.empty(4)
    if step<1.e-12:
        r[:] = q+dt*hold.qdot(q,w)
    else:
        r[:] = np.cos(.5*step)*q+(2*dt*np.sin(.5*step)/step)*hold.qdot(q,w)
    return r/np.sqrt(r@r)


@njit
def matched(y,p,dy,dt):
    # The old solver advances the lower centre, then applies v_new to
    # position. Change coordinates before updating so the step matches.
    w = y[14:17]
    arm = hold.rotate(y[3:7])@p.rL
    acc = dy[11:14]+hold.cross(dy[14:17],arm)+hold.cross(w,hold.cross(w,arm))
    vel = y[11:14]+hold.cross(w,arm)+dt*acc
    out = y.copy()
    out[14:] += dt*dy[14:]
    for offset in (3,7):
        i = 14 if offset==3 else 17
        out[offset:offset+4] = advance_quat(y[offset:offset+4],out[i:i+3],dt)
    newArm = hold.rotate(out[3:7])@p.rL
    out[:3] = y[:3]+arm+dt*vel-newArm
    out[11:14] = vel-hold.cross(out[14:17],newArm)
    return out


@njit
def observe(y,p,origin,sole,obs):
    L,U = hold.rotate(y[3:7]),hold.rotate(y[7:11])
    arm = L@p.rL
    pl = origin+y[:3]+arm
    vl = y[11:14]+hold.cross(y[14:17],arm)
    pu = origin+y[:3]+U@p.rU
    wall = np.zeros(2)
    for i in range(4):
        tip = L@p.tips[i]
        depth = y[2]+tip[2]-p.wallZ
        speed = y[13]+hold.cross(y[14:17],tip)[2]
        if depth>0:
            wall[i//2] += min(p.wallCap,p.wallK*depth+p.wallC*max(0.,speed))
    return np.array([pl[1],pl[2],np.arctan2(L[2,1],L[1,1]),np.arctan2(U[2,1],U[1,1]),
                     vl[1],vl[2],y[14],y[17],wall.sum(),min(wall),obs[2],0.,
                     clearance(y,origin,sole),(p.mL*pl[1]+p.mU*pu[1])/(p.mL+p.mU)])


@njit(nogil=True,cache=True)
def integrate(y,p,origin,sole,props,commands,dt,rk):
    # Commands stop one tick before the earliest original floor impulse.
    n = len(commands)
    estimated = np.empty((n,14))
    min_margin = np.full(5,1.e15)
    lateral = np.zeros(4)
    count = stop = 0
    for i in range(n):
        if clearance(y,origin,sole)<=0.:
            stop = 1
            break
        a,A = variable(y,p,props,commands[i,0],commands[i,1])
        min_margin = np.minimum(min_margin,A[2:7])
        if min(min_margin)<=0.:
            stop = 2
            break
        lateral = np.maximum(lateral,np.array([abs(y[0]),abs(y[11]),
                max(abs(y[5]),abs(y[6]),abs(y[9]),abs(y[10])),
                max(abs(y[15]),abs(y[16]),abs(y[18]),abs(y[19]))]))
        estimated[i] = observe(y,p,origin,sole,A)
        count = i+1
        if i==n-1:
            break
        if not rk:
            y = matched(y,p,a,dt)
            continue
        # Sensitivity: linearly interpolate each supplied signal, without
        # re-integrating or changing the recorded controller.
        mid = .5*(commands[i]+commands[i+1])
        s1 = y+.5*dt*a
        b,B = variable(s1,p,props,mid[0],mid[1])
        s2 = y+.5*dt*b
        c,C = variable(s2,p,props,mid[0],mid[1])
        s3 = y+dt*c
        d,D = variable(s3,p,props,commands[i+1,0],commands[i+1,1])
        if min(clearance(s1,origin,sole),clearance(s2,origin,sole),clearance(s3,origin,sole))<=0.:
            stop = 1
            break
        min_margin = np.minimum(min_margin,np.minimum(B[2:7],np.minimum(C[2:7],D[2:7])))
        if min(min_margin)<=0.:
            stop = 2
            break
        y = y+dt/6*(a+2*b+2*c+d)
        for offset in (3,7):
            q = y[offset:offset+4]
            q /= np.sqrt(q@q)
    return estimated[:count],min_margin,lateral,stop


def summarize(row,observed,predicted):
    values,minimum,lateral,stop = predicted
    n = len(values)
    require(n and np.isfinite(values).all() and np.isfinite(minimum).all(),'Invalid replay')
    dt = row['dt']
    start = round(12/dt)
    reference = observed[:n,2:]
    error = abs(values-reference)
    high = np.argmax(error,axis=0)
    idx = sorted({*range(0,n,round(.25/dt)),n-1,*map(int,high)})
    trace = [dict(tick=start+i,model=values[i].tolist(),original=reference[i].tolist()) for i in idx]
    return dict(endTick=start+n-1,stop=[None,'Sole reached floor','Changed load regime'][stop],
                peakErrors=dict(zip(COLUMNS[2:],error.max(axis=0).tolist())),
                peakTicks=dict(zip(COLUMNS[2:],(start+high).tolist())),
                minPullN=minimum[0],minWallN=minimum[1],wallSpareN=minimum[2],
                jointMarginRad=minimum[3],usageSpare=minimum[4],
                minGapM=float(min(values[:,12])),lateral=lateral.tolist(),trace=trace)


def name(row):
    return row['shape']+'-'+str(round(1.e6*row['dt']))


def sources():
    pins = {}
    for path in (hold.OUTPUT,flex.OUTPUT,flex.STATES,hold.modes.tensors.OUTPUT,
                 'project/posture-path.json','project/entry-inputs.json','scripts/floor_return.py',
                 'scripts/nine_hold_decay.py','scripts/nine_hold_decay_laws.py',
                 'scripts/nine_descent_replay.py'):
        pins[path] = sha256((ROOT/path).read_bytes()).hexdigest()
    return pins


def simulate(row,path):
    dt,shape,kg = row['dt'],row['shape'],row['kg']
    digest = sha256(path.read_bytes()).hexdigest()
    data = np.load(path,allow_pickle=False)
    require(data.shape==(round(24/dt)+1,len(COLUMNS)) and np.isfinite(data).all(),'Incomplete data')
    state, = [r for r in read(flex.STATES)['rows'] if r['dt']==dt and r['kg']==kg]
    top,contact = [state['samples'][k] for k in ('top','contact')]
    start = top['tick']
    cut = contact['tick']
    require(start==round(12/dt) and data[start,:10].tolist()==[top['paidM'],top['speed'],*top['q'],*top['v']]
            and data[cut,13]==contact['floorN']>0 and np.all(data[start:cut,13]==0)
            and np.min(data[start:cut,14])>0,'Changing floor or hold reference')
    # Pass only the two original command channels to the time solver.
    observed = data[start:cut]
    inputs = np.ascontiguousarray(observed[:,:2])
    runs = {}
    for label,rk in [('matched',False),('rk4',True)]:
        predicted = integrate(*setup(row),inputs,dt,rk)
        runs[label] = summarize(row,observed,predicted)
        r = runs[label]
        print(name(row),label,r['stop'],r['endTick'],r['peakErrors'],flush=True)
    require(sha256(path.read_bytes()).hexdigest()==digest,'Changed commands')
    return dict(shape=shape,kg=kg,dt=dt,rawHash=state['rawHash'],floorHash=state['floorHash'],
                sampleHash=digest,contactTick=cut,**runs)


def generate(folder,work,selection):
    pins = sources()
    require(read(hold.OUTPUT)['sources']==hold.sources(),'Changed hold laws')
    work.mkdir(parents=True,exist_ok=True)
    items = [r for r in read(flex.OUTPUT)['rows'] if not selection or name(r) in selection]
    require(items and (not selection or len(items)==len(selection)),'Missing configuration')
    def job(row):
        target = work/(name(row)+'.json')
        require(not target.exists(),'Use a fresh output path')
        result = simulate(row,folder/(name(row)+'.npy'))
        require(pins==sources(),'Changed simulation inputs')
        with target.open('x',encoding='utf8',newline='\n') as stream:
            json.dump(dict(pins=pins,result=result),stream,allow_nan=False)
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(job,items))


def report(work):
    pins = sources()
    archive = read(SOURCE)
    require(archive['columns']==COLUMNS and archive['sources'][flex.STATES]==pins[flex.STATES],
            'Changed input definition')
    rows = []
    for base in archive['rows']:
        saved = read(work/(name(base)+'.json'))
        row = saved['result']
        require(saved['pins']==pins and all(row[k]==base[k] for k in
                ('shape','kg','dt','sampleHash','floorHash','rawHash')),'Unverified source')
        rows.append(row)
    require(len({(r['shape'],r['dt']) for r in rows})==4 and len(rows)==4,'Missing rollout')
    pins[SOURCE] = sha256((ROOT/SOURCE).read_bytes()).hexdigest()
    return dict(sources=pins,rows=rows,columns=COLUMNS[2:],
                lateralColumns=['jointX','jointVX','maxQuaternionYZ','maxOmegaYZ'],
                scope='Equal measured model payouts and rates with no new controller response. '
                'Start at the 12 s state and exclude the first floor reaction and all later ticks. '
                'The matched update advances the lower centre. RK4 advances the common joint.',
                landing=None,physicalFit=None,stability=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path)
    parser.add_argument('--work',type=Path,required=True)
    parser.add_argument('--select',nargs='+')
    parser.add_argument('--output',type=Path)
    args = parser.parse_args()
    if args.folder:
        generate(args.folder,args.work,args.select)
    if args.output:
        data = report(args.work)
        with args.output.open('x',encoding='utf8',newline='\n') as fp:
            json.dump(data,fp,indent=2,allow_nan=False)
            fp.write('\n')
