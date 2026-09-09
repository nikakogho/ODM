"""Experimental split-rotor supported runtime with explicit load-side brake.

Connected equations are inherited unchanged. Inertia partition is provisional;
this does not add rotor housing reactions or qualify launch routing.
"""
from copy import deepcopy
import math
from . import stage12a2_energy_ports as e


def split_step(output_inertia,motor_inertia,output_speed,motor_speed,motor_torque,load_torque,brake_torque,motor_friction,dt):
    output=e.rotor_step(output_inertia,output_speed,0.,load_torque,brake_torque,dt)
    motor=e.rotor_step(motor_inertia,motor_speed,motor_torque,0.,motor_friction,dt)
    work=motor_torque*motor['angle_rad']; load=load_torque*output['angle_rad']
    change=output['kinetic_change_j']+motor['kinetic_change_j']
    loss=output['brake_work_j']+motor['brake_work_j']
    return dict(output=output,motor=motor,motor_work_j=work,load_work_j=load,kinetic_change_j=change,
                loss_j=loss,residual_j=change-work+load+loss)


class SplitPhysics(e.PhysicsPorts):
    def __init__(self,eyes,memory,load_inertia,owner):
        super().__init__(eyes,'consistent'); self.memory=memory; self.load_inertia=load_inertia; self.owner=owner

    def line_state(self,s,side,state,runtime):
        row=super().line_state(s,side,state,runtime)
        capacity=s.drive.tail_tension_n*math.exp(s.drive.capstan_mu*2*math.pi*s.drive.capstan_wraps)
        if row['tension'] > capacity:
            raise e.EnergyError('Capstan traction envelope exceeded; continuous slip is not modeled')
        return row

    def axis_update(self,s,axis,tension,brake_fraction,bus_voltage,dt):
        side=next((k for k,v in self.owner.state.axes.items() if v is axis),None)
        if side is None: raise e.EnergyError('Axis identity missing')
        memory=self.memory[side]; old=deepcopy(axis); d=s.i21.a5b.drive
        if not 0 < dt <= d.current_loop_tau_s: raise e.EnergyError('Split current decay requires dt within current time constant')
        if axis.clutch_locked and not axis.limiter_tripped:
            if memory['disconnected']: raise e.EnergyError('Clutch reengagement needs a synchronization law; unsupported')
            try:
                result=super().axis_update(s,axis,tension,brake_fraction,bus_voltage,dt)
                memory['omega']=axis.omega_rad_per_s*d.total_ratio; memory['disconnected']=False
                return result
            except e.EnergyError as ex:
                if 'disconnected motor rotor' not in str(ex): raise
                axis.__dict__.update(deepcopy(old.__dict__)); axis.limiter_tripped=True; axis.fault_code='TORQUE_LIMITER_TRIP'
        if not memory['disconnected']: memory['omega']=old.omega_rad_per_s*d.total_ratio
        memory['disconnected']=True
        # Local spring-brake interlock: does not wait for the central motor-stop
        # sequence after the motor is mechanically disconnected. Response is a
        # provisional required characteristic, not a measured part claim.
        memory['disconnected_s']+=dt
        fraction=min(1.,memory['disconnected_s']/memory['brake_apply_s'])
        brake_fraction=max(brake_fraction,fraction*fraction*(3-2*fraction))
        jm=(d.output_inertia_kg_m2-self.load_inertia)/d.total_ratio**2
        if jm<=0: raise e.EnergyError('Split inertia must sum to declared connected inertia')
        # Disconnected motor is commanded to zero current; residual current
        # decays through the same declared current-loop time constant.
        axis.phase_command_a=0.; axis.phase_current_a=old.phase_current_a*(1-dt/d.current_loop_tau_s)
        torque=d.motor_kt_n_m_per_a*axis.phase_current_a
        load=(tension-d.tail_tension_n)*d.capstan_radius_m
        r=split_step(self.load_inertia,jm,old.omega_rad_per_s,memory['omega'],torque,load,
                     brake_fraction*d.brake_output_torque_n_m,d.motor_kt_n_m_per_a*d.motor_no_load_current_a,dt)
        memory['omega']=r['motor']['omega_rad_per_s']; memory['maximum_residual_j']=max(memory['maximum_residual_j'],abs(r['residual_j']))
        axis.omega_rad_per_s=r['output']['omega_rad_per_s']; friction=r['motor']['brake_work_j']; brake=r['output']['brake_work_j']
        motor_loss=d.motor_resistance_ohm*axis.phase_current_a**2+friction/dt
        terminal=r['motor_work_j']/dt+d.motor_resistance_ohm*axis.phase_current_a**2
        dc=terminal/d.esc_efficiency+d.esc_idle_power_w if terminal>=0 else terminal*d.esc_efficiency+d.esc_idle_power_w
        esc_loss=dc-terminal
        axis.motor_temperature_deg_c=old.motor_temperature_deg_c+(motor_loss-(old.motor_temperature_deg_c-d.ambient_deg_c)/d.motor_thermal_resistance_k_per_w)*dt/d.motor_thermal_capacitance_j_per_k
        axis.esc_temperature_deg_c=old.esc_temperature_deg_c+(esc_loss-(old.esc_temperature_deg_c-d.ambient_deg_c)/d.esc_thermal_resistance_k_per_w)*dt/d.esc_thermal_capacitance_j_per_k
        axis.motor_loss_j=old.motor_loss_j+motor_loss*dt; axis.esc_loss_j=old.esc_loss_j+esc_loss*dt
        axis.brake_energy_j=old.brake_energy_j+brake; axis.gearbox_loss_j=old.gearbox_loss_j
        port=dict(angle_rad=r['output']['angle_rad'],mean_omega_rad_per_s=r['output']['angle_rad']/dt,
            omega_rad_per_s=axis.omega_rad_per_s,kinetic_change_j=r['kinetic_change_j'],drive_work_j=r['motor_work_j']-friction,
            motor_work_j=r['motor_work_j'],load_work_j=r['load_work_j'],brake_work_j=brake,gearbox_loss_j=0.,motor_friction_j=friction,
            tail_work_j=d.tail_tension_n*d.capstan_radius_m*r['output']['angle_rad'],drive_torque_n_m=0.)
        return dict(motor_rpm=memory['omega']*60/(2*math.pi),current_limit=0.,drive_torque=0.,brake_torque=brake_fraction*d.brake_output_torque_n_m,
            load_torque=load,dc_power=dc,motor_mechanical_power=r['motor_work_j']/dt,motor_loss=motor_loss,esc_loss=esc_loss,gearbox_loss=0.,
            static_brake=axis.omega_rad_per_s==0.,mean_omega_rad_per_s=port['mean_omega_rad_per_s'],energy_port=port)


class SplitWorld(e.EnergyWorld):
    def __init__(self,dynamic,case,initial,eyes,*,dt_s=None,load_inertia=.06,brake_apply_s=.03):
        super().__init__(dynamic,case,initial,eyes,dt_s=dt_s)
        if not 0<load_inertia<dynamic.i22b.i21.a5b.drive.output_inertia_kg_m2: raise e.EnergyError('Invalid inertia split')
        e.finite(brake_apply_s,'brake apply time',positive=True)
        self.split_load_inertia=load_inertia
        self.split_rotors={side:dict(axis_side=side,omega=initial.axes[side].omega_rad_per_s*dynamic.i22b.i21.a5b.drive.total_ratio,disconnected=False,maximum_residual_j=0.,disconnected_s=0.,brake_apply_s=brake_apply_s) for side in e.prior.SIDES}
        self.physics=SplitPhysics(eyes,self.split_rotors,load_inertia,self)

    def _step(self):
        super()._step()
        for side in e.prior.SIDES:
            paid=self.state.projectiles[side].paid_length_m
            if not self.base.i21.a5b.cable.base.short_length_regularization_m < paid <= self.base.i21.a5b.total_cable_length_m:
                raise e.EnergyError('Finite line inventory exhausted; end-stop impact not modeled')

    def snapshot(self):
        memory=self.__dict__.pop('split_rotors'); inertia=self.__dict__.pop('split_load_inertia')
        try: base=super().snapshot()
        finally: self.split_rotors=memory; self.split_load_inertia=inertia
        doc=dict(kind='E04_SPLIT_SUPPORTED',base=base,rotors=deepcopy(memory),load_inertia=inertia,load_side_brake=True)
        doc['integrity_sha256']=e.prior.integrity(doc); return doc

    @classmethod
    def restore(cls,dynamic,case,eyes,document,*,dt_s=None,load_inertia=.06,brake_apply_s=.03):
        if set(document)!={'kind','base','rotors','load_inertia','load_side_brake','integrity_sha256'} or document['kind']!='E04_SPLIT_SUPPORTED' or e.prior.integrity(document)!=document['integrity_sha256'] or document['load_side_brake'] is not True or document['load_inertia']!=load_inertia:
            raise e.EnergyError('Changed or invalid split snapshot')
        if set(document['rotors'])!=set(e.prior.SIDES): raise e.EnergyError('Missing rotor')
        for side,r in document['rotors'].items():
            if set(r)!={'axis_side','omega','disconnected','maximum_residual_j','disconnected_s','brake_apply_s'} or r['axis_side']!=side or type(r['disconnected']) is not bool or not math.isfinite(r['omega']) or not math.isfinite(r['maximum_residual_j']) or r['maximum_residual_j']<0 or not math.isfinite(r['disconnected_s']) or r['disconnected_s']<0 or r['brake_apply_s']!=brake_apply_s: raise e.EnergyError('Invalid rotor memory')
        obj=e.EnergyWorld.restore(dynamic,case,eyes,document['base'],dt_s=dt_s)
        obj.__class__=cls; obj.split_rotors=deepcopy(document['rotors']); obj.split_load_inertia=load_inertia
        obj.physics=SplitPhysics(eyes,obj.split_rotors,load_inertia,obj)
        if obj.snapshot()!=document: raise e.EnergyError('Noncanonical split state')
        return obj
