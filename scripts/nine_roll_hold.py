"""Three-equation static roll screen at the frozen 12 s hold."""
from hashlib import sha256
import json
from math import sin, cos, sqrt, dist
from pathlib import Path
from scripts import nine_lateral_law as law
from scripts.nine_lateral_split import ROOT, read, require

OUTPUT = 'project/nine-roll-hold.json'
REF = 'project/light-reference.json'
# At 12 s, total centre height, from column 9 of the matched floor logs.
COM = {(60,250):1.4296910165478294, (60,500):1.4296910177635054,
       (120,250):1.599207671824741, (120,500):1.5992076740714658}
TIP_RADII = [.8215780852098707,.5004748602531124]


def verify_geometry():
    from scripts import nine_short_stock as short
    for kg in (60,120):
        if kg==60:
            _,model,tips = short.lighter('revised')
        else:
            with short.stock.static.profile(120):
                _,model,tips = short.stock.lighter('revised')
        require(all(abs(dist(model.eye,t[1:])-r)<1e-10 and t[0]==0
                    for t,r in zip(tips,TIP_RADII,strict=True)), 'Changed tip radii')
        require(model.anchor[0]==read(REF)['rows'][0]['reference']['line']['end'][1],
                'Changed anchor height')


def solve(fun):
    # Variables in m, m, rad. Central differences with pivoted elimination.
    x = [0.,0.,0.]
    for _ in range(8):
        r = fun(*x)
        if max(map(abs,r))<1e-8:
            return x
        J = [[-e] for e in r]
        for j in range(3):
            step = [float(i==j)*1e-7 for i in range(3)]
            lo,hi = [fun(*(a+s*b for a,b in zip(x,step))) for s in (-1,1)]
            for i in range(3):
                J[i].insert(j,(hi[i]-lo[i])/2e-7)
        for j in range(3):
            pivot = max(range(j,3),key=lambda i:abs(J[i][j]))
            J[j],J[pivot] = J[pivot],J[j]
            div = J[j][j]
            require(abs(div)>1e-10,'Singular tangent')
            J[j] = [a/div for a in J[j]]
            for i in range(3):
                if i!=j:
                    J[i] = [a-J[i][j]*b for a,b in zip(J[i],J[j])]
        x = [a+row[3] for a,row in zip(x,J)]
    raise ValueError('No local root')


def case(base,row,hold,cy,offset):
    a,A,b = (base[k] for k in ('eyeHalfM','anchorHalfM','wallHalfM'))
    w = hold['weightN']
    def state(x,y,r):
        c,s = cos(r),sin(r)
        lines = []
        for side in (-1,1):
            u,v = side*a*c,side*a*s
            dx,dy,dz = side*A-x-u,row['heightM']-y-v,row['depthM']
            L = sqrt(dx*dx+dy*dy+dz*dz)
            t = row['stiffnessNPerM']*max(0,L-row['paidM'])
            lines.append([t*d/L for d in (dx,dy,dz)]+[t])
        (lx,ly,lz,_),(rx,ry,rz,_) = lines
        mz = a*(c*(ry-ly)-s*(rx-lx))+offset['gravityNm']*c+w*cy*s
        return [lx+rx,ly+ry-w,mz],lines
    x,y,r = solve(lambda *p:state(*p)[0])
    residual,lines = state(x,y,r)
    lz,rz = [p[2] for p in lines]
    normal = lz+rz
    c,s = cos(r),sin(r)
    # Unknown height of original wall pressure centroid relative to eye
    # midpoint. Both original tip radii are smaller than 1 m.
    require(max(TIP_RADII)<1.,'Centroid bound exceeded')
    def split(height):
        return (a*c*(rz-lz)+height*s*normal)/(b*c)
    diffs = sorted(split(h) for h in (-1.,1.))
    wall = [(normal+i*split(0))/2 for i in (-1,1)]
    require(max(map(abs,residual))<1e-8 and max(abs(x),abs(y),abs(r))<.001
            and min(p[3] for p in lines)>0 and max(map(abs,diffs))<normal,
            'Failed local screen')
    return dict(momentKgMm=offset['momentKgMm'],shiftMm=x*1000,riseMm=y*1000,rollRad=r,
                residual=residual,lineVerticalN=[p[1] for p in lines],linesN=lines,wallN=wall,
                wallDifferenceRangeN=diffs,
                yawResidualEqualSidesNm=sorted(-b*c*d for d in diffs),
                equalSideCentroidRequiredM=-a*c*(rz-lz)/(normal*s) if s else None,
                normalResidualRecordedN=normal-hold['wallN'],
                linePitchNm=a*s*(rz-lz),pitchResidualNm=None,contactSolution=None)


def report():
    base = read(law.BASE)
    frozen = read(law.OUTPUT)
    require(frozen==law.report(),'Changed frozen law')
    anchor, = {r['reference']['line']['end'][1] for r in read(REF)['rows']}
    rows = []
    for row,old in zip(frozen['rows'],base['rows'],strict=True):
        kg,dt = row['kg'],row['dt']
        require(old['floorHash']==row['floorHash'],'Wrong hold')
        cy = COM[kg,round(dt*1e6)]-anchor+row['heightM']
        cases = [case(base,row,old['hold'],cy,v) for v in old['cases']]
        zero,pos,neg = cases
        for k in ('shiftMm','rollRad'):
            require(abs(zero[k])<1e-9 and abs(pos[k]+neg[k])<1e-8,'Reflection mismatch')
        require(abs(pos['riseMm']-neg['riseMm'])<1e-8,'Height mismatch')
        rows.append(dict(kg=kg,dt=dt,comYM=cy,floorHash=row['floorHash'],cases=cases))
    files = [law.BASE,law.OUTPUT,REF,'scripts/nine_roll_hold.py','scripts/wide_contact_cases.py',
             'scripts/nine_short_stock.py','scripts/timed_floor.py','scripts/nine_range_landing.py']
    return dict(eyeToTipRadiiM=TIP_RADII,
                sources={p:sha256((ROOT/p).read_bytes()).hexdigest() for p in files},
                rows=rows,scope='Only Fx, Fy, Mz solved. Lines are left then right, '
                'each Fx, Fy, Fz, pull. Wall split shown at assumed zero centroid height. '
                'Ranges vary the wall centroid from -1 to +1 m relative to the eyes.',
                dynamicBalance=None,physicalFit=None)


if __name__=='__main__':
    import sys
    short,tall = sys.argv[1:]
    verify_geometry()
    law.verify_raw(short,tall)
    for (kg,step),expected in COM.items():
        folder = short if kg==60 else tall
        raw = Path(folder)/str(kg)/f'floor-{step}.json'
        require(json.loads(raw.read_bytes())[0][9]==expected,'Changed centre height')
    data = report()
    with (ROOT/OUTPUT).open('x',encoding='utf8',newline='\n') as out:
        json.dump(data,out,indent=2,allow_nan=False)
        out.write('\n')
