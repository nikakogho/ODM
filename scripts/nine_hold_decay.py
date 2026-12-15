"""Nonlinear, fixed-payout free response near the 12 s suspended roots."""
import argparse
from collections import namedtuple
from hashlib import sha256
import json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from numba import njit

from scripts import nine_hold_modes as modes, nine_hold_decay_laws as laws

ROOT,read,require = modes.ROOT,modes.read,modes.require
flex = modes.flex
OUTPUT = 'project/nine-hold-decay.json'
DURATION = 12
PARAMS = namedtuple('Params','mL mU g rL rU IL IU eyes tips anchors wallZ paidM lineK lineC '
                    'wallK wallC wallCap drag halfW halfH')


def pack(p):
    return PARAMS(**p)


def setup(row,case):
    f = row['frozen']
    kg,dt = row['kg'],row['dt']
    trial, = [r['trial'] for r in read(modes.MOTION)['rows'] if (r['kg'],r['dt'])==(kg,dt)]
    tensor, = [r for r in read(modes.tensors.OUTPUT)['rows']
               if (r['kg'],r['dt'],r['cellsPerSide'])==(kg,dt,881)]
    require(f['rawHash']==trial['rawHash'] and case['ok'] and case['segments']['ok'],
            'Changed hold or body')
    b = trial['body']
    q = np.array(case['q'])
    R = flex.rigid.rotation(q[3:6])
    pitch,yaw,roll = q[3:6]
    mul = flex.native.quat_mul
    quat = flex.orientation
    lower = mul(quat([0.,0.,roll]),mul(quat([0.,yaw,0.]),quat([pitch+f['lowerRad'],0.,0.])))
    upper = mul(lower,quat(case['jointVectorRad']))
    j = np.array(f['joint'])
    y = np.r_[q[:3]+R@j,lower,upper,np.zeros(9)]
    wall = read('simulation/scenarios/integration_i2_supported_transition_3d.json')['wall_contact']
    rU = np.array(b['upperCentre'])+[case['momentKgMm']*.001/b['upperKg'],0.,0.]
    p = dict(mL=b['lowerKg'],mU=b['upperKg'],g=f['gravity'],
             rL=np.array(tensor['lowerLocalM']),rU=rU,IL=np.array(tensor['localKgM2']),
             IU=np.diag(b['upperInertia']),anchors=np.array(f['anchors']),
             halfW=wall['contact_half_width']['value'],halfH=wall['contact_half_height']['value'],
             **laws.constants(kg,f['paidM']))
    for key in ('tips','eyes'):
        p[key] = np.ascontiguousarray((np.asarray(f[key])-j)@flex.rx(f['lowerRad']))
    for key in ('wallZ','paidM','lineK','wallK','wallCap'):
        p[key] = f[key]
    np.testing.assert_allclose(p['rL'],-np.array(b['lowerCentre']),rtol=0,atol=1.e-10)
    return y,p


@njit
def skew(x):
    a,b,c = x
    return np.array([[0.,-c,b],[c,0.,-a],[-b,a,0.]])


@njit
def cross(a,b):
    return np.array([a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]])


@njit
def rotate(q):
    w,x,y,z = q/np.sqrt(q@q)
    return np.array([[1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)],
                     [2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)],
                     [2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)]])


@njit
def qdot(q,w):
    # Angular rates are in world axes.
    result = np.empty(4)
    result[0] = -.5*(q[1:]@w)
    result[1:] = .5*(q[0]*w+cross(w,q[1:]))
    return result


@njit
def rhs(y,p):
    j,v = y[:3],y[11:14]
    wl,wu = y[14:17],y[17:20]
    L,U = rotate(y[3:7]),rotate(y[7:11])
    tau,energy,jointLoss,margin = laws.joint(L,U,wl,wu)
    force = np.zeros(3)
    lower = -tau
    upper = tau.copy()
    minPull,minWall,spare = 1.e15,1.e15,1.e15
    lineLoss,wallLoss,dragLoss = 0.,0.,0.
    eye = np.zeros(3)
    for i in range(2):
        arm = L@p.eyes[i]
        eye += .5*(j+arm)
        d = p.anchors[i]-j-arm
        chord = np.sqrt(d@d)
        unit = d/chord
        rate = -unit@(v+cross(wl,arm))
        extension = max(0.,chord-p.paidM)
        spring = extension*p.lineK
        pull = max(0.,spring+p.lineC*rate) if extension>0. else 0.
        lineLoss += (pull-spring)*rate
        energy += .5*spring*extension
        minPull = min(minPull,pull)
        force += pull*unit
        lower += cross(arm,pull*unit)
    nsum = 0.
    cop = np.zeros(3)
    for i in range(4):
        arm = L@p.tips[i]
        depth = max(0.,j[2]+arm[2]-p.wallZ)
        speed = max(0.,v[2]+cross(wl,arm)[2])
        normal = p.wallK*depth+p.wallC*speed if depth>0. else 0.
        spare = min(spare,p.wallCap-normal)
        normal = min(p.wallCap,normal)
        minWall = min(minWall,normal)
        nsum += normal
        cop += normal*arm
        wallLoss += (normal-p.wallK*depth)*speed
        energy += .5*p.wallK*depth**2
        force[2] -= normal
        lower[0] -= normal*arm[1]
        lower[1] += normal*arm[0]
    rL,rU = L@p.rL,U@p.rU
    total = p.mL+p.mU
    centre = (p.mL*rL+p.mU*rU)/total
    delta = cop/max(1.e-20,nsum)-centre
    remaining = 1.-max(abs(delta[0])/p.halfW,abs(delta[1])/p.halfH,1.-spare/p.wallCap)
    # The unknowns are the acceleration of the common joint and two
    # independent angular accelerations. Eliminate the internal force.
    A = np.zeros((9,9))
    rhs9 = np.empty(9)
    rhs9[:3],rhs9[3:6],rhs9[6:] = force,lower,upper
    for i in range(3):
        A[i,i] = total
    for k in range(2):
        if k==0:
            m,r,w,I = p.mL,rL,wl,L@p.IL@L.T
        else:
            m,r,w,I = p.mU,rU,wu,U@p.IU@U.T
        vel = v+cross(w,r)
        dragLoss += p.drag*(vel@vel)
        energy += .5*(m*(vel@vel)+w@(I@w))+m*p.g*(j[1]+r[1])
        F = -p.drag*vel-m*cross(w,cross(w,r))
        F[1] -= m*p.g
        S = skew(r)
        a = 3+3*k
        A[:3,a:a+3] = -m*S
        A[a:a+3,:3] = m*S
        A[a:a+3,a:a+3] = I-m*(S@S)
        rhs9[:3] += F
        rhs9[a:a+3] += cross(r,F)-cross(w,I@w)
    out = np.empty(20)
    out[:3],out[3:7],out[7:11] = v,qdot(y[3:7],wl),qdot(y[7:11],wu)
    out[11:] = np.linalg.solve(A,rhs9)
    obs = np.array([energy,lineLoss+wallLoss+jointLoss+dragLoss,minPull,minWall,spare,
                    margin,remaining,eye[0],lineLoss,wallLoss,jointLoss,dragLoss])
    return out,obs


@njit(nogil=True)
def integrate(y,p,dt,n,stride):
    # Composite RK4 dissipation quadrature uses the same stage weights.
    rows = np.empty((n//stride+2,17))
    margins = np.full(5,1.e15)
    losses = np.zeros(4)
    peaks = np.zeros(4)
    peakTimes = np.zeros(4)
    error = 0.
    count = 0
    initial = rhs(y,p)[1]
    for i in range(n+1):
        a,A = rhs(y,p)
        margins = np.minimum(margins,A[2:7])
        shift = A[7]-initial[7]
        error = max(error,abs(A[0]-initial[0]+losses.sum()))
        window = min(3,i*4//n)
        if abs(shift)>peaks[window]:
            peaks[window],peakTimes[window] = abs(shift),i*dt
        if i%stride==0 or min(margins)<=0:
            rows[count,0] = i*dt
            rows[count,1:13] = A
            rows[count,13:17] = losses
            count += 1
        if i==n or min(margins)<=0:
            break
        b,B = rhs(y+.5*dt*a,p)
        c,C = rhs(y+.5*dt*b,p)
        d,D = rhs(y+dt*c,p)
        margins = np.minimum(margins,np.minimum(B[2:7],np.minimum(C[2:7],D[2:7])))
        if min(margins)<=0:
            if i%stride!=0:
                rows[count,0] = i*dt
                rows[count,1:13] = A
                rows[count,13:17] = losses
                count += 1
            break
        losses += dt/6*(A[8:]+2*B[8:]+2*C[8:]+D[8:])
        y += dt/6*(a+2*b+2*c+d)
        for start in (3,7):
            quat = y[start:start+4]
            quat /= np.sqrt(quat@quat)
    return rows[:count],margins,peaks,peakTimes,error,y


def sources():
    pins = laws.sources()
    for path in (modes.OUTPUT,flex.OUTPUT,modes.tensors.OUTPUT,'scripts/nine_hold_decay.py'):
        pins[path] = sha256((ROOT/path).read_bytes()).hexdigest()
    return pins


def run(job):
    row,case = job
    dt,bias = row['dt'],case['momentKgMm']
    y,props = setup(row,case)
    p = pack(props)
    dy,rest = rhs(y,p)
    acc = float(max(abs(dy[11:])))
    require(acc<1.e-7 and min(rest[2:7])>0,'Incorrect release pose')
    kick = -.010 if bias<0 else .010
    y[11] = kick
    initial = .5*(p.mL+p.mU)*kick**2
    obs,margins,peaks,times,error,final = integrate(y,p,dt,round(DURATION/dt),round(.05/dt))
    require(np.isfinite(obs).all() and np.isfinite(final).all(),'Nonfinite trajectory')
    require(abs(obs[0,1]-rest[0]-initial)<1.e-9,'Wrong kick')
    trace = [[r[0],(r[8]-rest[7])*1000,r[1]-rest[0],sum(r[13:]),r[3],r[4]] for r in obs]
    last = obs[-1]
    terms = ['line slack','wall contact lost','wall cap','joint limit','wall centre']
    failed = [reason for reason,v in zip(terms,margins) if v<=0]
    stop = ', '.join(failed) or None
    result = dict(momentKgMm=bias,initialSpeedMps=kick,restAcceleration=acc,
                  disturbanceJ=initial,endS=last[0],stop=stop,remainingJ=last[1]-rest[0],
                  lossJ=last[13:].tolist(),minPullN=margins[0],minWallN=margins[1],
                  wallSpareN=margins[2],jointMarginRad=margins[3],usageSpare=margins[4],
                  maxBalanceErrorJ=error,peakMm=(peaks*1000).tolist(),peakTimesS=times.tolist(),
                  trace=trace,finalState=final.tolist())
    print(row['shape'],dt,bias,stop,'retained',result['remainingJ']/initial,
          'error',error/initial,'peaks',peaks*1000,flush=True)
    return result


def report():
    pin = sources()
    for module in (modes,flex,modes.tensors):
        require(read(module.OUTPUT)['sources']==module.sources(),'Changed source '+module.OUTPUT)
    data = read(flex.OUTPUT)
    jobs = [(r,c) for r in data['rows'] for c in r['cases']]
    require(len(jobs)==12,'Missing roots')
    # JIT warm-up at rest. Both worker threads share the compiled function.
    y,p = setup(*jobs[0])
    integrate(y,pack(p),jobs[0][0]['dt'],1,1)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(run,jobs))
    rows = []
    for i,ref in enumerate(data['rows']):
        cases = results[3*i:3*i+3]
        params = laws.constants(ref['kg'],ref['frozen']['paidM'])
        rows.append(dict(shape=ref['shape'],kg=ref['kg'],dt=ref['dt'],cases=cases,**params))
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,rows=rows,durationS=DURATION,
                traceColumns=['s','eyeShiftMm','excessJ','dissipatedJ','minPullN','minWallN'],
                lossOrder=['lines','wall','joint','drag'],
                scope='Fixed payout and fixed anchors. Original 881 cells. Fully nonlinear '
                'two-segment free response about a suspended static pose. No floor or motor control.',
                fullReturn=None,physicalFit=None,stability=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use an absent output path')
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,allow_nan=False,indent=2)
        stream.write('\n')
