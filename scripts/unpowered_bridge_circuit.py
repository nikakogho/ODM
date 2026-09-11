"""Opt-in averaged diode-off circuit with motor/gear and finite DC bus."""
import numpy as np
from scipy.integrate import solve_ivp
from scripts import unpowered_bridge_port as port,passive_rate_quadrature as quadrature
from simulation.src.odm_sim import r08_geared_circuit as geared


def network(model,bridge,mode,load=0.,connected=False,dump=False):
    mass,a,b=geared.network(model,0.,load,connected=connected,dump=dump,isolated=True);c=model.circuit
    if mode==0:a[0,:]=0.;b[0]=0.
    elif mode in (-1,1):
        a[0,0]=-c.motor_resistance-bridge.conducting_resistance_ohm;a[0,4]=-mode;b[0]=-2*mode*bridge.diode_drop_V;a[4,0]=mode
    else:raise ValueError('Known diode mode')
    return a/np.diag(mass)[:,None],b/np.diag(mass)


def energy(model,y):
    c=model.circuit;i,wm,wo,delta,bus,ocv=y
    return float(.5*c.inductance*i*i+.5*c.inertia*wm*wm+.5*model.output_inertia*wo*wo+.5*model.mesh_stiffness*delta*delta+.5*c.bus_capacity*bus*bus+.5*c.chemical_capacity*(ocv*ocv-c.empty_voltage**2))


def simulate(model,bridge,initial,duration,*,tolerance=1e-9,load=0.,connected=False,dump=False):
    y=np.asarray(initial,dtype=float).copy();c=model.circuit
    if y.shape!=(6,) or not np.all(np.isfinite(y)) or not 0<y[4]<c.maximum_bus_voltage or not c.empty_voltage<=y[5]<=c.full_voltage or type(duration) not in (int,float) or not np.isfinite(duration) or duration<=0 or not 1e-12<=tolerance<=1e-3 or not np.isfinite(load) or any(type(v) is not bool for v in (connected,dump)):raise ValueError('Complete bounded diode circuit run')
    before=energy(model,y);time=0.;ledgers=np.zeros(9);projection=0.;events=[];mode=port.evaluate(bridge,c,y[0],y[1],y[4])['mode'];intervals=0;domain_terminated=False;max_bus=float(y[4])
    for _ in range(20):
        a,b=network(model,bridge,mode,load,connected,dump);origin=y.copy();active=np.arange(1,6) if mode==0 else np.arange(6)
        def state(increment):
            z=origin.copy();z[active]+=increment;return z
        def rhs(t,increment):return (a@state(increment)+b)[active]
        def event(t,increment):
            z=state(increment);return abs(c.kt*z[1])-(z[4]+2*bridge.diode_drop_V)-port.voltage_roundoff(c.kt*z[1],z[4]) if mode==0 else mode*z[0]
        event.terminal=True;event.direction=1 if mode==0 else -1
        def bus_limit(t,increment):return state(increment)[4]-c.maximum_bus_voltage
        bus_limit.terminal=True;bus_limit.direction=1
        sol=solve_ivp(rhs,(time,duration),np.zeros(len(active)),jac=a[np.ix_(active,active)],method='Radau',rtol=tolerance,atol=tolerance*.01,events=(event,bus_limit),dense_output=True,max_step=min(.0001,duration/10))
        if not sol.success:raise RuntimeError(sol.message)
        if sol.t[-1]<=time:raise RuntimeError('Unresolved grazing diode event')
        def rates(t):
            z=state(sol.sol(t));i,wm,wo,delta,bus,ocv=z;row=port.evaluate(bridge,c,i,wm,bus,selected=mode);ib=(ocv-bus)/c.battery_resistance if connected else 0.;rate=wm/model.ratio-wo;torque=model.mesh_stiffness*delta+model.mesh_damping*rate
            return np.array([c.motor_resistance*i*i+c.viscous*wm*wm,row['diode_heat_rate'],c.battery_resistance*ib*ib,bus*bus/c.dump_resistance if dump else 0.,0.,model.mesh_damping*rate*rate,model.output_viscous*wo*wo,load*wo,-c.kt*i+c.viscous*wm+model.output_viscous*wo+torque*(1/model.ratio-1)])
        for lo,hi in zip(sol.t[:-1],sol.t[1:]):ledgers+=quadrature.integrate(rates,float(lo),float(hi),tuple(range(7)),atol=1e-11*(hi-lo)/duration)
        y=state(sol.y[:,-1]);previous=time;time=float(sol.t[-1]);intervals+=len(sol.t)-1;max_bus=max(max_bus,max(float(state(z)[4]) for z in sol.y.T))
        if len(sol.t_events[1]):domain_terminated=True;break
        if time>=duration:break
        if time<=previous:raise RuntimeError('Unresolved grazing diode event')
        old=mode
        if mode!=0:projection-=.5*c.inductance*y[0]**2;y[0]=0.;mode=0
        else:mode=-1 if c.kt*y[1]>0 else 1
        events.append(dict(time=time,before=old,after=mode))
    else:raise RuntimeError('Diode event budget')
    return dict(completed=time>=duration and not domain_terminated,time=time,domain_terminated=domain_terminated,sampled_max_bus_voltage=max_bus,final_state=y.tolist(),ledgers=ledgers.tolist(),projection_work=projection,mode=mode,events=events,intervals=intervals,energy_error=energy(model,y)+sum(ledgers[:8])-projection-before,scope='Averaged diode-off motor/gear/capacitor circuit; stops at declared bus-domain limit. No automatic BMS/dump, parasitics, three-phase commutation or cable integration')
