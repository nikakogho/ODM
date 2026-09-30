"""Provisional viscous/inertial restriction composite, not calibrated valve data.

Low-drop circular-pore resistance = Sampson access + Poiseuille tube.
The compressible inviscid nozzle law supplies the high-flow comparison.
Adding their pressure losses is an explicit engineering interpolation, not
an exact compressible/transitional-flow solution. See the model contract.
"""
import math


def blend(inviscid_kg_s,*,area_m2,upstream_Pa,downstream_Pa,temperature_K,gas_constant,
          viscosity_Pa_s,length_m,discharge_coefficient,parallel_paths=1):
    values=(inviscid_kg_s,area_m2,upstream_Pa,downstream_Pa,temperature_K,gas_constant,viscosity_Pa_s,length_m,discharge_coefficient)
    if any(not math.isfinite(x) for x in values) or min(inviscid_kg_s,area_m2,viscosity_Pa_s,length_m)<0 or min(upstream_Pa,downstream_Pa,temperature_K,gas_constant,discharge_coefficient)<=0 or discharge_coefficient>1:
        raise ValueError('Finite physical restriction inputs required')
    if type(parallel_paths) is not int or not 1<=parallel_paths<=4:raise ValueError('One to four parallel identical paths required')
    if upstream_Pa<=downstream_Pa or area_m2==0 or inviscid_kg_s==0:return 0.
    if viscosity_Pa_s==0:return inviscid_kg_s
    radius=math.sqrt(area_m2)/math.sqrt(parallel_paths*discharge_coefficient*math.pi)
    density=upstream_Pa/(gas_constant*temperature_K)
    scale=density*(upstream_Pa-downstream_Pa)*parallel_paths/viscosity_Pa_s
    # Conductance form avoids inverse fourth powers of a closing opening.
    # Multiply the large scale first so representable subnormal flow survives.
    laminar=radius*(radius*(radius*scale))/(3+8*length_m/(math.pi*radius))
    if laminar==0.:return 0.  # IEEE underflow only, not a physical flow cutoff.
    # deltaP = R*m + deltaP*(m/m_inviscid)^2. Rationalized positive root.
    if inviscid_kg_s>laminar:
        inverse=laminar/inviscid_kg_s
        return laminar*2/(math.hypot(1,2*inverse)+1)
    ratio=inviscid_kg_s/laminar
    return inviscid_kg_s*2/(math.hypot(ratio,2)+ratio)
