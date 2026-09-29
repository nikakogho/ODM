"""Exact signed distance to an open grooved finite-rim meridian.

Positive inside solid, with outward normal. Nearest points include real
corners; nonunique normals on sharp boundaries/deep medial axes reject.
The circular cable cross-section uses an offset of this distance, not an
intersection of independently offset Boolean fields.
"""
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
        count=0
        for i in range(5):
            if squared[i]<1e-26:count+=1
        if count>1:raise ValueError('Exactly on a sharp corner has a nonunique normal')
        if k==0:normal=np.array([major-rho,-z])/minor
        elif k==1 or k==2:normal=np.array([1.,0.])
        else:normal=np.array([0.,1. if k==3 else -1.])
        return 0.,normal,k
    if inside:
        for i in range(5):
            if i!=k and abs(squared[i]-squared[k])<1e-20 and np.linalg.norm(candidates[i]-candidates[k])>1e-10:raise ValueError('Nonunique deep-interior closest surface normal')
    direction=(candidates[k]-np.array([rho,z]))/distance if inside else (np.array([rho,z])-candidates[k])/distance
    return distance if inside else -distance,direction,k
