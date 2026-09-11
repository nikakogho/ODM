"""Preloaded motor-hold reference; parameters are assumptions, not motor ratings."""
from dataclasses import replace
import math
import numpy as np
from scripts.run_supported_flux_reference import fixture,h


def initial(ratio=16.):
    m,s=fixture(4);m=replace(m,gear=replace(m.gear,ratio=ratio));y=np.array(s.physical);size=14+6*m.mechanical.cells;c=m.gear.circuit
    # The previous brake reaction is the equivalent required output drive torque.
    reaction=float(h.drive.evaluate(m,y,caps=(0.,1000.))[1]['port_forces'][1]);current=reaction/(m.gear.ratio*c.kt);power=(c.motor_resistance+c.esc_resistance)*current**2
    ocv=float(y[size+5]);discriminant=ocv**2-4*c.battery_resistance*power
    if discriminant<=0:raise ValueError('No high-voltage DC-bus equilibrium at this assumed hold loss')
    bus=(ocv+math.sqrt(discriminant))/2;duty=(c.motor_resistance+c.esc_resistance)*current/bus
    if abs(duty)>1:raise ValueError('Required hold voltage exceeds inverter duty range')
    y[size]=current;y[size+3]=reaction/m.gear.mesh_stiffness;y[size+4]=bus
    state=replace(s,physical=tuple(y));h.drive.evaluate(m,state.physical,duty,caps=(1000.,0.))
    return m,state,float(duty),dict(required_output_torque_Nm=reaction,phase_current_A=current,bus_voltage_V=bus,battery_current_A=(ocv-bus)/c.battery_resistance,resistive_power_W=power,mesh_deflection_rad=y[size+3],scope='Preloaded static motor-hold reference at provisional resistance, gearing and mesh stiffness. No brake support, no claim of rated continuous capability.')
