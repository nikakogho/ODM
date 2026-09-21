"""Motor-only DC-equivalent comparison, not a refit or allowable-duty map."""
import math


def point(*,voltage,resistance,kt,viscous,rpm,resistance_convention):
    if resistance_convention!='equivalent_terminal':
        raise ValueError('Phase resistance cannot be inserted without a convention mapping')
    values=(voltage,resistance,kt,viscous,rpm)
    if any(type(v) not in (int,float) or not math.isfinite(v) for v in values) or min(voltage,resistance,kt)<=0 or min(viscous,rpm)<0:
        raise ValueError('Finite positive motor constants and nonnegative speed/drag required')
    omega=rpm*2*math.pi/60
    current=(voltage-kt*omega)/resistance
    torque=kt*current-viscous*omega
    copper=resistance*current**2; drag=viscous*omega**2
    return dict(current_A=current,shaft_torque_Nm=torque,shaft_power_W=torque*omega,
                copper_W=copper,drag_W=drag,
                power_residual_W=voltage*current-torque*omega-copper-drag)


def no_load(*,voltage,resistance,kt,viscous):
    omega=voltage/(kt+resistance*viscous/kt)
    return dict(rpm=omega*60/(2*math.pi),current_A=viscous*omega/kt)
