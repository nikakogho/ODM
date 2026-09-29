"""Analytic segment/radial-envelope screen for an assembly-Y drum.

Axial slabs are conservatively enlarged by rope radius. This checks the
barrel/flange solids, not the occupied flange bounding box or wound turns.
"""
import numpy as np


def radial_interval(p,q,low,high,rope_radius):
    p=np.asarray(p);q=np.asarray(q);d=q-p;lo=0.;hi=1.
    if abs(d[1])<1e-14:
        if not low-rope_radius<=p[1]<=high+rope_radius:return None
    else:
        a=(low-rope_radius-p[1])/d[1];b=(high+rope_radius-p[1])/d[1]
        lo=max(lo,min(a,b));hi=min(hi,max(a,b))
        if lo>hi:return None
    radial=p[[0,2]];change=d[[0,2]];den=change@change
    t=np.clip(-(radial@change)/den,lo,hi) if den>1e-30 else lo
    minimum=float(np.linalg.norm(radial+t*change));maximum=float(max(np.linalg.norm(radial+lo*change),np.linalg.norm(radial+hi*change)))
    return minimum,maximum


def inspect(points,geometry,rope_radius):
    g=geometry;W=g['width_m'];wall=g['core_radius_m']+g['barrel_wall_m'];flange=g['flange_radius_m'];t=g['flange_thickness_m'];inner=g['core_radius_m'];rows=[]
    for name,low,high,outer in [('barrel',-W/2,W/2,wall),('lower_flange',-W/2-t,-W/2,flange),('upper_flange',W/2,W/2+t,flange)]:
        gaps=[];crossings=[]
        for i,(p,q) in enumerate(zip(points[:-1],points[1:])):
            radii=radial_interval(p,q,low,high,rope_radius)
            if radii is None:continue
            gap=radii[0]-outer-rope_radius;gaps.append(dict(segment=i,radial_gap_m=gap))
            if gap < -1e-12 and radii[1]>inner-rope_radius:crossings.append(i)
        rows.append(dict(solid=name,segments=crossings,minimum_radial_gap_m=min((x['radial_gap_m'] for x in gaps),default=None),samples=gaps))
    return dict(solids=rows,passed=not any(x['segments'] for x in rows),roundoff_m=1e-12,
        limitation='Barrel and flange occupied solids only; no winding grip, rope/rope packing, mount or dynamic contact qualification.')
