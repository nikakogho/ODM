"""Explicit model-based gearbox-loss feedforward for the service reference.

Uses an assumed loss fraction and shaft-speed observation. These can differ
from plant truth in later uncertainty/sensor tests; not a calibrated controller.
"""
import math


def compensate(force_N,gear_speed_rad_s,*,loss_fraction=.06,speed_scale_rad_s=.01):
    values=(force_N,gear_speed_rad_s,loss_fraction,speed_scale_rad_s)
    if any(type(x) not in (int,float) or not math.isfinite(x) for x in values) or not 0<=loss_fraction<=.5 or speed_scale_rad_s<=0:raise ValueError('Finite bounded feedforward parameters required')
    if force_N==0:return 0.
    # F_net = F_mesh - lambda*|F_mesh|*tanh(omega/scale).
    # Invert that algebraic port law, rather than adding an unexplained force.
    direction=1. if force_N>0 else -1.
    return force_N/(1-loss_fraction*direction*math.tanh(gear_speed_rad_s/speed_scale_rad_s))
