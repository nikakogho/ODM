"""Exact distance to an open axisymmetric grooved-rim profile.

Independent geometry candidate: not yet substituted into the physical runtime.
Closest points include the real rim/groove corners, not a minimum of inflated
Boolean fields. Deep interior medial-axis points with nonunique normals reject.
"""
import argparse,hashlib,json
from pathlib import Path
import numpy as np


def closest(rho,z,outer,major,minor,width):
    opening=np.sqrt(minor*minor-(major-outer)**2)
    if width<=opening:raise ValueError('Groove opening must fit within finite rim width')
    theta0=np.arccos((outer-major)/minor);theta=np.arctan2(z,rho-major)
    if theta<0:theta+=2*np.pi
    theta=min(2*np.pi-theta0,max(theta0,theta))
    candidates=np.array([[major+minor*np.cos(theta),minor*np.sin(theta)],
        [outer,min(width,max(opening,z))],[outer,min(-opening,max(-width,z))],
        [min(outer,max(0.,rho)),width],[min(outer,max(0.,rho)),-width]])
    squared=(candidates[:,0]-rho)**2+(candidates[:,1]-z)**2;k=int(np.argmin(squared));distance=np.sqrt(squared[k])
    inside=rho<=outer and abs(z)<=width and (rho-major)**2+z*z>=minor*minor
    if distance<1e-13:
        active=[i for i in range(5) if squared[i]<1e-26]
        if len(active)>1:raise ValueError('Exactly on a sharp corner has a nonunique normal')
        if k==0:normal=np.array([major-rho,-z])/minor
        elif k in (1,2):normal=np.array([1.,0.])
        else:normal=np.array([0.,1. if k==3 else -1.])
        return 0.,normal,k,candidates[k]
    if inside:
        for i in range(5):
            if i!=k and abs(squared[i]-squared[k])<1e-20 and np.linalg.norm(candidates[i]-candidates[k])>1e-10:raise ValueError('Nonunique deep-interior closest surface normal')
    direction=(candidates[k]-np.array([rho,z]))/distance if inside else (np.array([rho,z])-candidates[k])/distance
    return distance if inside else -distance,direction,k,candidates[k]


def check():
    outer=.03;major=.032;minor=.006;width=.007;opening=np.sqrt(minor**2-(major-outer)**2);theta0=np.arccos((outer-major)/minor)
    th=np.linspace(theta0,2*np.pi-theta0,10001)
    contour=np.vstack((np.column_stack((major+minor*np.cos(th),minor*np.sin(th))),
        np.column_stack((np.full(10001,outer),np.linspace(opening,width,10001))),
        np.column_stack((np.full(10001,outer),np.linspace(-width,-opening,10001))),
        np.column_stack((np.linspace(0.,outer,10001),np.full(10001,width))),
        np.column_stack((np.linspace(0.,outer,10001),np.full(10001,-width)))))
    max_distance=max_gradient=0.;count=0
    for point in np.random.default_rng(85).uniform([.001,-.015],[.05,.015],(200,2)):
        depth,n,_,_=closest(*point,outer,major,minor,width)
        sampled=np.min(np.linalg.norm(contour-point,axis=1));max_distance=max(max_distance,abs(abs(depth)-sampled))
        h=1e-8;grad=np.array([(closest(*(point+np.eye(2)[i]*h),outer,major,minor,width)[0]-closest(*(point-np.eye(2)[i]*h),outer,major,minor,width)[0])/(2*h) for i in range(2)])
        max_gradient=max(max_gradient,float(np.linalg.norm(grad+n)));count+=1
    # A point outside the upper rim/cap corner has the diagonal normal and
    # corner distance, not a face's signed Boolean minimum.
    direction=np.array([1.,1.])/np.sqrt(2);point=np.array([outer,width])+.001*direction
    depth,n,_,_=closest(*point,outer,major,minor,width)
    assert abs(depth+.001)<1e-12 and np.linalg.norm(n-direction)<1e-12
    depth,n,_,_=closest(major-minor,0.,outer,major,minor,width)
    assert depth==0 and np.linalg.norm(n-[1.,0.])<1e-12
    assert max_distance<2e-7 and max_gradient<1e-6
    return dict(passed=True,samples=count,dense_contour_distance_error_m=max_distance,normal_gradient_error=max_gradient,
        scope='Independent meridional geometry candidate, not an integrated guide or trajectory')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path);args=p.parse_args();result=check()
    result['source_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    if args.output:
        if args.output.exists():raise ValueError('Fresh output required')
        args.output.mkdir(parents=True);(args.output/'summary.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(result)
