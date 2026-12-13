"""Check whether line overlap survives a change of drawing width. No physical fit inference."""
from hashlib import sha256
import json
import math
from pathlib import Path

from scripts import span_proxy as base

ROOT, V = base.ROOT, base.V
PLAN = ROOT/'work/arm-width-v1/protocol.json'
TABLE = ROOT/'project/arm-width.json'
SURVEY = ROOT/'project/body-envelope.json'


def piecewise(line, arm, scale):
    """Independent minimum in the scaled drawing, splitting at the ends of the shaft."""
    (x,y,z),(r,h,_) = arm
    a,b = line
    d = V.sub(b,a)
    bottom,top = y-h+r,y+h-r
    cuts = [0.,1.]
    if d[1]:
        cuts += [(k-a[1])/d[1] for k in (bottom,top) if 0<(k-a[1])/d[1]<1]
    cuts.sort()
    best = math.inf
    for left,right in zip(cuts,cuts[1:]):
        middle = a[1]+d[1]*(left+right)/2
        centre = min(top,max(bottom,middle))
        offset = [(a[0]-x*scale)/scale,0.,a[2]-z]
        slope = [d[0]/scale,0.,d[2]]
        if middle!=centre:
            offset[1],slope[1] = a[1]-centre,d[1]
        norm = V.dot(slope,slope)
        t = max(left,min(right,-V.dot(offset,slope)/norm)) if norm else left
        best = min(best,math.hypot(*(c+t*m for c,m in zip(offset,slope))))
    return best-r


def classify(line, arm, scale):
    if not (scale>0 and math.isfinite(scale)):
        raise ValueError('Expected positive finite scale')
    centre,half = arm
    r = half[0]
    axis = [V.add(centre,(0.,sign*(half[1]-r),0.)) for sign in (-1,1)]
    inverse = [(x/scale,y,z) for x,y,z in line]
    gap = base.nearest(inverse,axis)['distance_m']-r
    if not abs(gap-piecewise(line,arm,scale))<1e-10:
        raise ValueError('Independent minimum disagrees')
    xs = [p[0] for p in inverse]
    overlap = min(xs)<=centre[0]+r and max(xs)>=centre[0]-r
    if not overlap and gap<0:
        raise ValueError('Unexplained intersection')
    return base.classify(gap),overlap


def report():
    previous = json.loads((base.PLAN.parent/'summary.json').read_bytes())
    if previous['hashes']!=base.hashes():
        raise ValueError('Review changed overlay inputs')
    movie = json.loads(base.DATA.read_bytes())
    arms,joint = base.registration(movie)
    survey = json.loads(SURVEY.read_bytes())
    sizes = survey['landmarks_mm']
    width = 2000*(arms['right'][0][0]+arms['right'][1][0])
    if width!=1000 or arms['left'][0][0]!=-arms['right'][0][0]:
        raise ValueError('Review drawing dimensions')
    rows = [dict(name=name,width_mm=w,inside=0,outside=0,unresolved=0,projected_overlap=0)
            for name,w in [('Original',int(width)),('Upper arms',sizes['bideltoidbreadth'][1]),
                           ('Forearms',sizes['forearmforearmbreadth'][1])]]
    frames = 0
    for run in movie['runs']:
        for frame in run['frames']:
            frames += 1
            q = V.quat_normalize(frame['upper_q'])
            if math.dist(V.sub(frame['upper'],V.rotate(q,joint)),frame['joint'])>=base.EPS:
                raise ValueError('Upper joint registration changed')
            for side in base.SIDES:
                line = [V.rotate(V.quat_conjugate(q),V.sub(frame[side+k],frame['upper']))
                        for k in ('_eye','_anchor')]
                for row in rows:
                    status,overlap = classify(line,arms[side],row['width_mm']/width)
                    row[status] += 1
                    row['projected_overlap'] += int(overlap)
    if frames*2!=previous['line_frames'] or rows[0]['inside']!=previous['inside']:
        raise ValueError('Failed original overlay control')
    paths = (PLAN,SURVEY,base.DATA,base.PLAN.parent/'summary.json',Path(__file__))
    hashes = {p.relative_to(ROOT).as_posix():sha256(p.read_bytes()).hexdigest() for p in paths}
    return dict(scope=__doc__,hashes=hashes,frames=frames,sample_n=survey['sample_n'],rows=rows)


if __name__=='__main__':
    result = report()
    with TABLE.open('x',encoding='utf-8',newline='\n') as out:
        print(json.dumps(result,indent=2,allow_nan=False),file=out)
    print(result['rows'])
