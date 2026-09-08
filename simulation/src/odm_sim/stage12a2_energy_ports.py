"""Energy-consistent reduced cable and capstan ports. Simulation only."""
from __future__ import annotations
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
import math
from pathlib import Path

from . import stage12a_shared_timeline as prior
from .stage12a_supported_kernel import KERNEL_FIELDS, INITIAL_FIELDS
from .stage12a2_owned_kernel import OwnedKernel, OwnedPhysicsKernel

ENERGY_KEYS = ("material_flux_j", "motor_work_j", "drive_work_j", "load_work_j", "brake_work_j", "gearbox_loss_j", "motor_friction_j", "tail_work_j", "rotor_kinetic_change_j", "maximum_rotor_residual_j", "maximum_body_residual_j", "maximum_interface_mismatch_j", "interface_mismatch_j")


def source_manifest():
    return {**prior.source_manifest(), "scripts/extract_stage12a2_ports.py": prior.sha(prior.ROOT/"scripts/extract_stage12a2_ports.py")}


class EnergyError(prior.TimelineError): pass


def finite(value, name, *, positive=False, nonnegative=False):
    if type(value) not in (int,float) or not math.isfinite(value) or (positive and value<=0) or (nonnegative and value<0): raise EnergyError("invalid "+name)
    return float(value)


def cable_energy_port(length, chord, radial, payout, ea, termination_k, cable_c, termination_c):
    """Unilateral Kelvin-Voigt series reduction with an explicit moving-length flux."""
    length=finite(length,"length",positive=True); chord=finite(chord,"chord",nonnegative=True)
    ea=finite(ea,"EA",positive=True); termination_k=finite(termination_k,"termination stiffness",positive=True)
    cable_c=finite(cable_c,"cable damping",nonnegative=True); termination_c=finite(termination_c,"termination damping",nonnegative=True)
    radial=finite(radial,"radial speed"); payout=finite(payout,"payout speed")
    k=1/(length/ea+1/termination_k)
    dk=-k*k/ea
    c=k*k*(cable_c*(length/ea)**2+termination_c/termination_k**2)
    extension=max(0.,chord-length); rate=radial-payout
    elastic=k*extension
    tension=max(0.,elastic+c*rate) if extension>0 else 0.
    dissipation=(tension-elastic)*rate if extension>0 else 0.
    return {"stiffness_n_per_m":k,"stiffness_derivative_n_per_m2":dk,"damping_n_s_per_m":c,
            "extension_m":extension,"tension_n":tension,"stored_energy_j":.5*k*extension**2,
            "damping_power_w":dissipation,"material_flux_power_w":.5*dk*extension**2*payout,
            "boundary_power_w":-tension*payout,"body_endpoint_power_w":-tension*radial,
            "stored_energy_rate_w":elastic*rate+.5*dk*extension**2*payout}


def rotor_step(inertia, omega, drive_torque, load_torque, brake_capacity, dt):
    """Exact constant-torque Coulomb brake step, splitting stop/reversal events."""
    inertia=finite(inertia,"inertia",positive=True); dt=finite(dt,"dt",positive=True)
    omega=finite(omega,"omega"); drive_torque=finite(drive_torque,"drive torque")
    load_torque=finite(load_torque,"load torque"); brake_capacity=finite(brake_capacity,"brake capacity",nonnegative=True)
    net=drive_torque-load_torque; remaining=dt; w=omega; angle=0.; friction=0.; segments=[]
    for _ in range(2):
        if remaining<=0: break
        if w==0 and abs(net)<=brake_capacity:
            segments.append({"duration_s":remaining,"angle_rad":0.,"brake_torque_n_m":net,"mode":"HOLD"}); remaining=0.; break
        direction=math.copysign(1.,w if w else net)
        brake=direction*brake_capacity; alpha=(net-brake)/inertia
        stop=-w/alpha if w*alpha<0 else math.inf
        h=min(remaining,stop)
        theta=w*h+.5*alpha*h*h
        next_w=0. if stop<=remaining else w+alpha*h
        angle+=theta; friction+=brake*theta
        segments.append({"duration_s":h,"angle_rad":theta,"brake_torque_n_m":brake,"mode":"SLIDE"})
        w=next_w; remaining-=h
    if remaining>1e-12*dt: raise EnergyError("unresolved brake event")
    kinetic=.5*inertia*(w*w-omega*omega)
    return {"omega_rad_per_s":w,"angle_rad":angle,"mean_omega_rad_per_s":angle/dt,
            "drive_work_j":drive_torque*angle,"load_work_j":load_torque*angle,"brake_work_j":friction,
            "kinetic_change_j":kinetic,"residual_j":kinetic-(drive_torque-load_torque)*angle+friction,"segments":segments}


def gearbox_step(inertia, omega, motor_torque, ratio, eta_motor, eta_backdrive, load_torque, brake_capacity, dt, no_load_torque=0.):
    inertia=finite(inertia,"inertia",positive=True); dt=finite(dt,"dt",positive=True)
    omega=finite(omega,"omega"); load_torque=finite(load_torque,"load torque"); brake_capacity=finite(brake_capacity,"brake capacity",nonnegative=True)
    ratio=finite(ratio,"ratio",positive=True)
    for eta in (eta_motor,eta_backdrive):
        if not 0<finite(eta,"efficiency")<=1: raise EnergyError("efficiency outside (0,1]")
    motor_torque=finite(motor_torque,"motor torque")
    no_load_torque=finite(no_load_torque,"no-load torque",nonnegative=True)
    def branch(direction):
        shaft=motor_torque-direction*no_load_torque
        mode="MOTORING" if shaft*direction>=0 else "GENERATING"
        return shaft*ratio*(eta_motor if mode=="MOTORING" else 1/eta_backdrive), mode
    lower,upper=branch(1.)[0],branch(-1.)[0]
    w=omega; remaining=dt; angle=brake_work=drive_work=motor_work=motor_friction=torque_impulse=0.; segments=[]
    # At zero speed the passive efficiency branches define a set-valued
    # stall interval. This reduced stiction closure is provisional, not a
    # measured breakaway torque or a claim of gearbox self-locking.
    for _ in range(2):
        if remaining<=0: break
        if w==0 and lower-brake_capacity<=load_torque<=upper+brake_capacity:
            segments.append({"duration_s":remaining,"angle_rad":0.,"mode":"HOLD"}); remaining=0.; break
        direction=math.copysign(1.,w) if w else (1. if load_torque<lower-brake_capacity else -1.)
        torque,mode=branch(direction)
        brake=direction*brake_capacity; alpha=(torque-load_torque-brake)/inertia
        stop=-w/alpha if w*alpha<0 else math.inf
        h=min(remaining,stop); theta=w*h+.5*alpha*h*h
        w=0. if stop<=remaining else w+alpha*h
        angle+=theta; brake_work+=brake*theta; drive_work+=torque*theta; motor_work+=motor_torque*ratio*theta; torque_impulse+=torque*h
        motor_friction+=no_load_torque*ratio*abs(theta)
        segments.append({"duration_s":h,"angle_rad":theta,"mode":mode})
        remaining-=h
    if remaining>1e-12*dt: raise EnergyError("unresolved gearbox event")
    kinetic=.5*inertia*(w*w-omega*omega)
    return {"omega_rad_per_s":w,"angle_rad":angle,"mean_omega_rad_per_s":angle/dt,"drive_work_j":drive_work,"load_work_j":load_torque*angle,"brake_work_j":brake_work,"kinetic_change_j":kinetic,
            "residual_j":kinetic-drive_work+load_torque*angle+brake_work,"segments":segments,"mode":"/".join(s["mode"] for s in segments),"drive_torque_n_m":torque_impulse/dt,"motor_work_j":motor_work,"motor_friction_j":motor_friction,"gearbox_loss_j":motor_work-motor_friction-drive_work}


def motor_current_command(output_torque, desired_speed, actual_speed, drive):
    """Inverse moving branch; desired direction selects breakaway at rest."""
    speed=actual_speed if abs(actual_speed)>1e-8 else desired_speed
    direction=math.copysign(1.,speed if speed else output_torque)
    shaft=output_torque/drive.total_ratio
    shaft=shaft/drive.gearbox_motoring_efficiency if output_torque*direction>=0 else shaft*drive.gearbox_backdrive_efficiency
    return shaft/drive.motor_kt_n_m_per_a+direction*drive.motor_no_load_current_a


class PhysicsPorts(OwnedPhysicsKernel):
    def __init__(self,eyes,mode):
        if mode not in ("legacy","consistent"): raise EnergyError("unknown accounting mode")
        self.eyes,self.mode=tuple(tuple(v) for v in eyes),mode

    def current_command(self, torque, axis, drive):
        return motor_current_command(torque,axis.command_speed_m_per_s,axis.omega_rad_per_s,drive)

    def line_state(self,s,side,state,runtime):
        row=prior.yoke._physical_line_state(s,self.eyes,side,state,runtime)
        if self.mode=="consistent":
            law=s.cable
            if not isinstance(law,prior.cable.SeriesTerminationCable): raise EnergyError("port requires the declared series termination reduction")
            port=cable_energy_port(runtime.paid_length_m,row["chord"],row["radial"],row["payout"],law.base.axial_rigidity_ea_n,law.termination_stiffness_n_per_m,law.base.reduced_axial_damping_n_s_per_m,law.termination_damping_n_s_per_m)
            if abs(row["tension"]-port["tension_n"])>1e-9: raise EnergyError("force and energy cable laws disagree")
            row["energy_port"]=port
        return row

    def mechanical_energy(self,s,state): return self._body_energy(s.i21,state)

    def battery_state(self,drive,soc,requested_power):
        row=prior.ascent._battery_state(drive,soc,requested_power)
        if self.mode=="consistent" and abs(row[0]*row[1]-requested_power)>1e-7:
            raise EnergyError("unallocated DC power: battery limit requires a modeled dump load or torque reduction")
        return row

    def evaluate(self,s,state,values,context,paid_transport_offset_s=0.):
        evaluation=super().evaluate(s,state,values,context,paid_transport_offset_s)
        if self.mode=="legacy": return evaluation
        loss=sum(row["energy_port"]["damping_power_w"] for row in evaluation.lines.values())+evaluation.body_kernel.joint_damping_power_w
        return replace(evaluation,internal_damping_power_w=loss)

    def axis_update(self,s,axis,tension,brake_fraction,bus_voltage,dt):
        old=deepcopy(axis)
        diag=prior.transition._axis_update(s,axis,tension,brake_fraction,bus_voltage,dt)
        if self.mode=="legacy":
            diag["mean_omega_rad_per_s"]=(old.omega_rad_per_s+axis.omega_rad_per_s)/2
            return diag
        d=s.i21.a5b.drive
        if not old.clutch_locked or axis.limiter_tripped: raise EnergyError("disconnected motor rotor physics is not modeled by this port")
        if dt>d.current_loop_tau_s: raise EnergyError("step cannot exceed current-loop time constant")
        torque=d.motor_kt_n_m_per_a*axis.phase_current_a
        load=(tension-d.tail_tension_n)*d.capstan_radius_m
        motion=gearbox_step(d.output_inertia_kg_m2,old.omega_rad_per_s,torque,d.total_ratio,d.gearbox_motoring_efficiency,d.gearbox_backdrive_efficiency,load,brake_fraction*d.brake_output_torque_n_m,dt,d.motor_kt_n_m_per_a*d.motor_no_load_current_a)
        motion["tail_work_j"]=d.tail_tension_n*d.capstan_radius_m*motion["angle_rad"]
        axis.omega_rad_per_s=motion["omega_rad_per_s"]
        axis.brake_energy_j=old.brake_energy_j+motion["brake_work_j"]
        axis.gearbox_loss_j=old.gearbox_loss_j+motion["gearbox_loss_j"]
        motor_power=motion["motor_work_j"]/dt
        copper=d.motor_resistance_ohm*axis.phase_current_a**2
        motor_loss=copper+motion["motor_friction_j"]/dt
        motor_cooling=(old.motor_temperature_deg_c-d.ambient_deg_c)/d.motor_thermal_resistance_k_per_w
        axis.motor_temperature_deg_c=old.motor_temperature_deg_c+(motor_loss-motor_cooling)*dt/d.motor_thermal_capacitance_j_per_k
        axis.motor_loss_j=old.motor_loss_j+motor_loss*dt
        terminal=motor_power+copper
        dc=terminal/d.esc_efficiency+d.esc_idle_power_w if terminal>=0 else terminal*d.esc_efficiency+d.esc_idle_power_w
        esc_loss=dc-terminal
        cooling=(old.esc_temperature_deg_c-d.ambient_deg_c)/d.esc_thermal_resistance_k_per_w
        axis.esc_temperature_deg_c=old.esc_temperature_deg_c+(esc_loss-cooling)*dt/d.esc_thermal_capacitance_j_per_k
        axis.esc_loss_j=old.esc_loss_j+esc_loss*dt
        diag.update(drive_torque=motion["drive_torque_n_m"],mean_omega_rad_per_s=motion["mean_omega_rad_per_s"],dc_power=dc,motor_mechanical_power=motor_power,motor_loss=motor_loss,esc_loss=esc_loss,gearbox_loss=motion["gearbox_loss_j"]/dt,energy_port=motion)
        return diag


class EnergyWorld(OwnedKernel,prior.WorldStepper):
    def __init__(self,dynamic,case,initial,eyes,*,dt_s=None,mode="consistent"):
        # The 1 ms fault case fails the fixed 0.02 J interface gate. Keep it
        # available for refinement experiments, but use 0.5 ms by default.
        if dt_s is None and mode=="consistent": dt_s=min(dynamic.physics_dt_s,.0005)
        self.physics=PhysicsPorts(eyes,mode)
        self.energy=dict.fromkeys(ENERGY_KEYS,0.)
        super().__init__(dynamic,case,initial,eyes,dt_s=dt_s)
        self._sources=source_manifest()
        self._binding=prior.digest({"base":self._binding,"mode":mode,"port_schema":1})

    def validate(self):
        super().validate()
        if set(self.energy)!=set(ENERGY_KEYS): raise EnergyError("energy ledger fields disagree")
        for key,value in self.energy.items(): finite(value,key)
        for key in ("brake_work_j","gearbox_loss_j","motor_friction_j","maximum_rotor_residual_j","maximum_body_residual_j","maximum_interface_mismatch_j"):
            if self.energy[key]<-1e-10: raise EnergyError("negative dissipated energy or residual bound")

    @contextmanager
    def _boundary(self): yield  # all force routing is instance-owned

    def _step(self):
        before=self.index; previous_work=self.actuator_work; previous_max=self.max_energy_residual
        OwnedKernel._step(self)
        if self.physics.mode=="legacy" or self.index==before: return
        weighted=prior.transition._weighted
        self.energy["material_flux_j"]+=weighted(self.stages,lambda row:sum(v["energy_port"]["material_flux_power_w"] for v in row.lines.values()))*self.dt
        for side in prior.SIDES:
            port=self.axis_diag[side]["energy_port"]
            for target,key in (("motor_work_j","motor_work_j"),("drive_work_j","drive_work_j"),("load_work_j","load_work_j"),("brake_work_j","brake_work_j"),("gearbox_loss_j","gearbox_loss_j"),("motor_friction_j","motor_friction_j"),("tail_work_j","tail_work_j"),("rotor_kinetic_change_j","kinetic_change_j")):
                self.energy[target]+=port[key]
        e=self.energy
        e["maximum_rotor_residual_j"]=max(e["maximum_rotor_residual_j"],abs(e["rotor_kinetic_change_j"]-e["drive_work_j"]+e["load_work_j"]+e["brake_work_j"]))
        # Difference between body-side RK4 tension work and drive-side explicit
        # tension work; exposed as splitting error, never silently balanced.
        high_work=sum(self.evaluation.lines[s]["tension"]*self.base.i21.a5b.capstan_radius_m*self.axis_diag[s]["energy_port"]["angle_rad"] for s in prior.SIDES)
        e["interface_mismatch_j"]+=(self.actuator_work-previous_work)-high_work
        e["maximum_interface_mismatch_j"]=max(e["maximum_interface_mismatch_j"],abs(e["interface_mismatch_j"]))
        signed=self.initial_energy+self.external_work+self.actuator_work+e["material_flux_j"]+self.constraint_work-self.internal_damping_loss-self.physics.mechanical_energy(self.base,self.state)
        self.ene_res=abs(signed)
        self.max_energy_residual=max(previous_max,self.ene_res)
        e["maximum_body_residual_j"]=self.max_energy_residual

    def snapshot(self):
        self.validate()
        if self._sources!=source_manifest(): raise EnergyError("source changed during run")
        excluded={"s","base","case","physics","_result","_binding","_sources","_failed"}
        document={"schema_version":1,"kind":"STAGE_12A2_ENERGY_RUNTIME","mode":self.physics.mode,"configuration_sha256":self._binding,"sources":self._sources,"hardware_predictive":False,"motion_authorized":False,"support_release_authorized":False,"memory":prior.encode_graph({k:v for k,v in self.__dict__.items() if k not in excluded})}
        document["integrity_sha256"]=prior.integrity(document)
        return document

    @classmethod
    def restore(cls,dynamic,case,eyes,document,*,dt_s=None,mode="consistent"):
        doc=deepcopy(document)
        keys={"schema_version","kind","mode","configuration_sha256","sources","hardware_predictive","motion_authorized","support_release_authorized","memory","integrity_sha256"}
        if set(doc)!=keys or doc["schema_version"]!=1 or doc["kind"]!="STAGE_12A2_ENERGY_RUNTIME" or prior.integrity(doc)!=doc["integrity_sha256"]: raise EnergyError("invalid energy runtime")
        if any(doc[k] is not False for k in ("hardware_predictive","motion_authorized","support_release_authorized")): raise EnergyError("non-authorizing state required")
        dt=(min(dynamic.physics_dt_s,.0005) if mode=="consistent" else dynamic.physics_dt_s) if dt_s is None else dt_s
        base=prior.digest({"dynamic":prior.plain(dynamic),"case":prior.plain(case),"eyes":eyes,"dt_s":dt})
        binding=prior.digest({"base":base,"mode":mode,"port_schema":1})
        if doc["mode"]!=mode or doc["configuration_sha256"]!=binding or doc["sources"]!=source_manifest(): raise EnergyError("stale inputs or source")
        memory=prior.decode_graph(doc["memory"])
        allowed=(KERNEL_FIELDS-{"s","base","case"})|{"eyes","finished","transport_reference","energy"}
        required=(INITIAL_FIELDS-{"base"})|{"index","dt_s","transport_reference","eyes","finished","energy"}
        if not required<=memory.keys() or memory.keys()-allowed: raise EnergyError("incomplete energy runtime")
        obj=cls.__new__(cls); obj.__dict__.update(memory)
        obj.s,obj.base,obj.case=dynamic,dynamic.i22b,case
        obj.physics=PhysicsPorts(eyes,mode)
        obj._binding,obj._sources,obj._result,obj._failed=binding,doc["sources"],None,False
        if obj.eyes!=tuple(tuple(v) for v in eyes) or obj.dt!=dt: raise EnergyError("runtime input mismatch")
        obj.validate()
        if obj.snapshot()!=doc: raise EnergyError("noncanonical runtime")
        return obj
