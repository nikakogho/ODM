"""Independent directional derivative diagnostic for the planar ALE energy."""
from dataclasses import replace
from pathlib import Path
import math
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r10_planar_cable as m
for n in (8,16,32,64,128,256):
    d=m.Model(cells=n,gravity=(0.,0.),viscosity=0)
    s=m.State(0,1,tuple((1.03*i/n,.01*math.sin(math.pi*i/n)) for i in range(n+1)),tuple((.02*math.cos(math.pi*i/n),0.) for i in range(n+1)))
    row=m.evaluate(d,s,-.1,.1,((-3.,0.),(3.,0.)))
    energies=[]; eps=1e-7
    for sign in (-1,1):
        t=replace(s,a=s.a-sign*.1*eps,b=s.b+sign*.1*eps,
                  positions=tuple(map(tuple,np.asarray(s.positions)+sign*eps*row['position_rate'])),
                  velocities=tuple(map(tuple,np.asarray(s.velocities)+sign*eps*row['acceleration'])))
        energies.append(m.evaluate(d,t)['energy'])
    derivative=(energies[1]-energies[0])/(2*eps)
    print(n,derivative-row['work']-row['transport']+row['loss'])
