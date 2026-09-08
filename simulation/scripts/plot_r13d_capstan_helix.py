"""Geometry and surface-velocity diagnostic from the actual helix primitive."""
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_capstan_helix as m
out=ROOT/'results/r13d-capstan-helix'; out.mkdir(parents=True,exist_ok=True)
g=m.Geometry(); points=np.array([m.frame(g,float(u))['point'] for u in np.linspace(0,1,1201)])
omega=.2/g.radius; speed=g.radius**2/g.arc_per_radian*omega; row=m.slip(g,.25,speed,omega)
fig=plt.figure(figsize=(11,5),constrained_layout=True); ax=fig.add_subplot(121,projection='3d')
ax.plot(*points.T*1000,lw=1.8); ax.set_xlabel('x (mm)'); ax.set_ylabel('y (mm)'); ax.set_zlabel('Axial position (mm)')
ax.set_box_aspect((60,60,33)); ax.set_title('Six separated turns: geometry reference')
second=fig.add_subplot(122)
second.bar(('Along rope','Sideways','Total magnitude'),(row['along_rope']*1000,row['sideways']*1000,row['speed']*1000))
second.axhline(0,color='black',lw=.8); second.set_ylabel('Relative surface slip (mm/s)')
second.set_title('Matching along-rope speed does not eliminate slip')
fig.suptitle('Fixed helical route, rotating cylinder — lateral routing constraint still required')
fig.savefig(out/'capstan-helix.png',dpi=160)
report={'checkpoint':'R13.d multi-turn geometry primitive','R13_complete':False,'radius_m':g.radius,'pitch_m':g.pitch,'turns':g.turns,
        'strand_diameter_m':g.diameter,'length_m':g.length,'axial_span_m':g.axial_span,'curvature_per_m':g.curvature,'torsion_per_m':g.torsion,
        'rotor_speed_rad_s':omega,'rope_speed_m_s':speed,'along_rope_slip_m_s':row['along_rope'],'sideways_slip_m_s':row['sideways'],
        'source_sha256':hashlib.sha256(Path(m.__file__).read_bytes()).hexdigest(),'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'scope':'Geometry and kinetic power primitive only. Not a solved pressure field, rotating groove, complete static contact or selected manufactured capstan.'}
(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report),flush=True)
