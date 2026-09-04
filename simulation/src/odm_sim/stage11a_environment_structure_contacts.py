"""Stage 11A environment, reduced structure and external-contact campaign."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
from typing import Any


class Stage11AError(ValueError):
    pass


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _integrity(document: dict[str, Any]) -> str:
    unsigned = deepcopy(document)
    unsigned.pop("integrity_sha256", None)
    return hashlib.sha256(json.dumps(unsigned, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def _resolve(root: Path, value: str) -> Path:
    path = Path(value)
    return path.resolve() if path.is_absolute() else (root / path).resolve()


def _positive(value: Any, name: str, *, zero: bool = False) -> float:
    x = float(value)
    if not math.isfinite(x) or (x < 0 if zero else x <= 0):
        raise Stage11AError(f"{name} must be finite and {'nonnegative' if zero else 'positive'}")
    return x


def _norm(v: list[float] | tuple[float, ...]) -> float:
    return math.sqrt(sum(float(x) ** 2 for x in v))


@dataclass(frozen=True)
class Scenario:
    source_path: Path
    root: Path
    raw: dict[str, Any]
    dependency_paths: dict[str, Path]
    stage10b_checkpoint: dict[str, Any]
    stage_a6_checkpoint: dict[str, Any]
    motion_history: list[dict[str, Any]]
    contact_history: list[dict[str, Any]]

    @property
    def environment(self) -> dict[str, Any]: return self.raw["environment"]
    @property
    def structure(self) -> dict[str, Any]: return self.raw["structure"]
    @property
    def contacts(self) -> dict[str, Any]: return self.raw["contacts"]
    @property
    def benchmarks(self) -> dict[str, Any]: return self.raw["benchmarks"]
    @property
    def gates(self) -> dict[str, Any]: return self.raw["acceptance_gates"]
    @property
    def not_modeled(self) -> tuple[str, ...]: return tuple(self.raw["not_modeled"])


def load_scenario(path: str | Path) -> Scenario:
    source = Path(path).resolve()
    raw = json.loads(source.read_text(encoding="utf-8"))
    root = source.parent.parent
    if raw.get("schema_version") != 1 or any(raw.get(key) is not False for key in ("hardware_predictive", "motion_authorized", "support_release_authorized")):
        raise Stage11AError("Stage 11A must remain schema 1, nonpredictive and non-authorizing")
    dependencies = {name: _resolve(root, value) for name, value in raw["dependencies"].items()}
    for name, dependency in dependencies.items():
        if not dependency.is_file():
            raise Stage11AError(f"missing dependency {name}: {dependency}")
    ten = json.loads(dependencies["stage10b_checkpoint"].read_text(encoding="utf-8"))
    a6 = json.loads(dependencies["stage_a6_checkpoint"].read_text(encoding="utf-8"))
    motion = json.loads(dependencies["stage10b_motion_history"].read_text(encoding="utf-8"))
    contact = json.loads(dependencies["stage_a6_contact_history"].read_text(encoding="utf-8"))
    if ten.get("integrity_sha256") != _integrity(ten) or ten.get("status") != "STAGE_10B_GUIDES_TERMINATIONS_CAPSTAN_STORAGE_PASSED":
        raise Stage11AError("Stage 10B checkpoint is stale or invalid")
    if a6.get("integrity_sha256") != _integrity(a6) or a6.get("status") != "STAGE_A6_DETAILED_ATTACHMENT_UNCERTAINTY_PASSED":
        raise Stage11AError("Stage A6 checkpoint is stale or invalid")
    if ten["provenance"]["scenario_sha256"] != _sha(dependencies["stage10b_scenario"]) or ten["provenance"]["model_sha256"] != _sha(dependencies["stage10b_model"]):
        raise Stage11AError("Stage 10B source provenance mismatch")
    if a6["provenance"]["scenario_sha256"] != _sha(dependencies["stage_a6_scenario"]) or a6["provenance"]["model_sha256"] != _sha(dependencies["stage_a6_model"]):
        raise Stage11AError("Stage A6 source provenance mismatch")
    if not motion or not contact or float(motion[-1]["rise_m"]) <= 0:
        raise Stage11AError("dependency histories are empty or incomplete")
    env = raw["environment"]
    for key in ("air_density_kg_per_m3", "body_drag_coefficient", "body_reference_area_m2", "cable_drag_coefficient", "cable_diameter_m", "exposed_cable_length_each_m", "number_of_cables", "minimum_property_scale", "maximum_property_scale"):
        _positive(env[key], f"environment.{key}")
    for key in ("air_density_temperature_slope_per_deg_c", "cable_ea_temperature_slope_per_deg_c", "structure_stiffness_temperature_slope_per_deg_c", "contact_damping_temperature_slope_per_deg_c"):
        if not math.isfinite(float(env[key])):
            raise Stage11AError(f"environment.{key} must be finite")
    if env["minimum_property_scale"] >= env["maximum_property_scale"]:
        raise Stage11AError("property scale bounds are reversed")
    for section in (raw["structure"], raw["contacts"], raw["benchmarks"]):
        for key, value in section.items():
            if isinstance(value, (int, float)):
                _positive(value, key, zero=("plane" in key or "ratio" in key))
            elif isinstance(value, list) and not all(math.isfinite(float(x)) for x in value):
                raise Stage11AError(f"{key} must be a finite vector")
    if int(raw["environment"]["number_of_cables"]) != raw["environment"]["number_of_cables"]:
        raise Stage11AError("number_of_cables must be integral")
    if raw["benchmarks"]["refined_time_step_s"] >= raw["benchmarks"]["time_step_s"]:
        raise Stage11AError("refined benchmark step must be smaller")
    if len(raw["cases"]) != int(raw["acceptance_gates"]["required_environment_case_count"]):
        raise Stage11AError("environment case count differs from gate")
    return Scenario(source, root, raw, dependencies, ten, a6, motion, contact)


def temperature_scales(environment: dict[str, Any], temperature_deg_c: float) -> dict[str, float]:
    if not math.isfinite(temperature_deg_c):
        raise Stage11AError("temperature must be finite")
    delta = temperature_deg_c - float(environment["reference_temperature_deg_c"])
    lower, upper = float(environment["minimum_property_scale"]), float(environment["maximum_property_scale"])
    def scale(key: str) -> float:
        return min(upper, max(lower, 1.0 + float(environment[key]) * delta))
    return {
        "air_density": scale("air_density_temperature_slope_per_deg_c"),
        "cable_ea": scale("cable_ea_temperature_slope_per_deg_c"),
        "structure_stiffness": scale("structure_stiffness_temperature_slope_per_deg_c"),
        "contact_damping": scale("contact_damping_temperature_slope_per_deg_c"),
    }


def drag_force(relative_air_velocity_m_per_s: list[float], density: float, coefficient: float, area_m2: float) -> dict[str, Any]:
    if len(relative_air_velocity_m_per_s) != 3 or not all(math.isfinite(float(x)) for x in relative_air_velocity_m_per_s):
        raise Stage11AError("drag velocity must be a finite 3-vector")
    for value, name in ((density, "density"), (coefficient, "coefficient"), (area_m2, "area")):
        _positive(value, name, zero=name == "coefficient")
    speed = _norm(relative_air_velocity_m_per_s)
    magnitude = 0.5 * density * coefficient * area_m2 * speed * speed
    force = [0.0, 0.0, 0.0] if speed == 0 else [magnitude * float(x) / speed for x in relative_air_velocity_m_per_s]
    return {
        "relative_velocity_m_per_s": list(relative_air_velocity_m_per_s), "speed_m_per_s": speed,
        "force_n": force, "magnitude_n": _norm(force),
        "closed_form_magnitude_n": magnitude, "identity_residual_n": _norm(force) - magnitude,
    }


def _rk4_scalar_step(state: tuple[float, float], dt: float, acceleration) -> tuple[float, float]:
    def f(y: tuple[float, float]) -> tuple[float, float]: return y[1], acceleration(y[0], y[1])
    def add(y, k, h): return y[0] + h * k[0], y[1] + h * k[1]
    k1 = f(state); k2 = f(add(state, k1, dt / 2)); k3 = f(add(state, k2, dt / 2)); k4 = f(add(state, k3, dt))
    return state[0] + dt * (k1[0] + 2*k2[0] + 2*k3[0] + k4[0]) / 6, state[1] + dt * (k1[1] + 2*k2[1] + 2*k3[1] + k4[1]) / 6


def sdof_free_response(*, mass: float, stiffness: float, damping_ratio: float, initial_velocity: float, duration: float, dt: float) -> dict[str, Any]:
    for value, name in ((mass,"mass"),(stiffness,"stiffness"),(initial_velocity,"initial velocity"),(duration,"duration"),(dt,"time step")):
        _positive(value, name)
    if not 0 <= damping_ratio < 1:
        raise Stage11AError("SDOF damping ratio must be in [0,1)")
    omega_n = math.sqrt(stiffness / mass); omega_d = omega_n * math.sqrt(1 - damping_ratio**2)
    damping = 2 * damping_ratio * math.sqrt(stiffness * mass)
    state = (0.0, initial_velocity); max_error = 0.0; max_energy_increase = 0.0
    initial_energy = 0.5 * mass * initial_velocity**2; previous_energy = initial_energy
    samples = []
    steps = int(round(duration / dt))
    for i in range(steps + 1):
        time = i * dt
        analytic = initial_velocity / omega_d * math.exp(-damping_ratio * omega_n * time) * math.sin(omega_d * time)
        max_error = max(max_error, abs(state[0] - analytic))
        energy = 0.5 * mass * state[1]**2 + 0.5 * stiffness * state[0]**2
        max_energy_increase = max(max_energy_increase, energy - previous_energy)
        previous_energy = energy
        if i % max(1, steps // 400) == 0: samples.append({"time_s":time,"displacement_m":state[0],"analytic_displacement_m":analytic,"velocity_m_per_s":state[1],"mechanical_energy_j":energy})
        if i < steps:
            state = _rk4_scalar_step(state, dt, lambda x,v: (-damping*v-stiffness*x)/mass)
    return {"natural_frequency_rad_per_s":omega_n,"damped_frequency_rad_per_s":omega_d,"maximum_analytic_displacement_error_m":max_error,"maximum_step_energy_increase_j":max_energy_increase,"final_displacement_m":state[0],"samples":samples}


def linear_impact_reference(*, mass: float, stiffness: float, damping_ratio: float, impact_speed: float, dt: float) -> dict[str, Any]:
    for value,name in ((mass,"mass"),(stiffness,"stiffness"),(impact_speed,"impact speed"),(dt,"time step")): _positive(value,name)
    if not 0 <= damping_ratio < 1: raise Stage11AError("impact damping ratio must be in [0,1)")
    damping = 2*damping_ratio*math.sqrt(stiffness*mass)
    omega_n=math.sqrt(stiffness/mass); omega_d=omega_n*math.sqrt(1-damping_ratio**2)
    analytic_restitution=math.exp(-damping_ratio*math.pi/math.sqrt(1-damping_ratio**2))
    state=(0.0,impact_speed); time=0.0; diss=0.0; impulse=0.0; peak=0.0
    max_steps=int(math.ceil(2*math.pi/omega_d/dt))
    for i in range(max_steps):
        old=state; old_diss=diss; old_impulse=impulse
        def acceleration(x,v): return (-stiffness*x-damping*v)/mass
        state=_rk4_scalar_step(state,dt,acceleration); time+=dt
        old_force=stiffness*old[0]+damping*old[1]; force=stiffness*state[0]+damping*state[1]
        impulse += 0.5*(old_force+force)*dt
        diss += 0.5*damping*(old[1]**2+state[1]**2)*dt
        peak=max(peak,stiffness*max(0.0,state[0])+damping*state[1])
        if i>1 and state[0] <= 0 and state[1] < 0:
            # Interpolate the separation event within the last fixed step.
            # Without this, restitution error is dominated by event timing,
            # not by the RK4 state integration.
            fraction=old[0]/(old[0]-state[0])
            separation_velocity=old[1]+fraction*(state[1]-old[1])
            separation_force=stiffness*0.0+damping*separation_velocity
            impulse=old_impulse+0.5*(old_force+separation_force)*(fraction*dt)
            diss=old_diss+0.5*damping*(old[1]**2+separation_velocity**2)*(fraction*dt)
            state=(0.0,separation_velocity); time=time-dt+fraction*dt
            break
    restitution=-state[1]/impact_speed
    initial=0.5*mass*impact_speed**2; final=0.5*mass*state[1]**2
    return {"analytic_restitution":analytic_restitution,"simulated_restitution":restitution,"restitution_error":abs(restitution-analytic_restitution),"contact_duration_s":time,"analytic_contact_duration_s":math.pi/omega_d,"peak_force_n":peak,"energy_residual_j":initial-final-diss,"momentum_residual_n_s":impulse-mass*(impact_speed-state[1])}


def penalty_contact(*, penetration_m: float, normal_speed_m_per_s: float, tangential_velocity_m_per_s: list[float], normal_stiffness: float, normal_damping: float, tangential_damping: float, friction_coefficient: float) -> dict[str, Any]:
    for value,name in ((penetration_m,"penetration"),(normal_stiffness,"normal stiffness"),(normal_damping,"normal damping"),(tangential_damping,"tangential damping"),(friction_coefficient,"friction")): _positive(value,name,zero=name in ("penetration","normal damping","tangential damping","friction"))
    if len(tangential_velocity_m_per_s)!=3 or not all(math.isfinite(float(x)) for x in tangential_velocity_m_per_s) or not math.isfinite(normal_speed_m_per_s): raise Stage11AError("contact velocities must be finite")
    normal_force=max(0.0,normal_stiffness*penetration_m+normal_damping*normal_speed_m_per_s) if penetration_m>0 else 0.0
    trial=[-tangential_damping*float(x) for x in tangential_velocity_m_per_s]; trial_mag=_norm(trial); cap=friction_coefficient*normal_force
    friction=trial if trial_mag<=cap or trial_mag==0 else [x*cap/trial_mag for x in trial]
    return {"normal_force_n":normal_force,"friction_force_n":friction,"friction_magnitude_n":_norm(friction),"friction_capacity_n":cap,"unilateral":normal_force>=0,"friction_capacity_residual_n":max(0.0,_norm(friction)-cap)}


def obstacle_clearance(history: list[dict[str, Any]], center: list[float], obstacle_radius: float, body_radius: float) -> dict[str, Any]:
    if len(center)!=3 or not all(math.isfinite(float(x)) for x in center): raise Stage11AError("obstacle center must be finite")
    _positive(obstacle_radius,"obstacle radius"); _positive(body_radius,"body radius")
    rows=[]
    for row in history:
        delta=[float(row["com_m"][i])-float(center[i]) for i in range(3)]
        rows.append((_norm(delta)-obstacle_radius-body_radius,float(row["elapsed_i2_2c_s"])))
    clearance,time=min(rows)
    return {"minimum_clearance_m":clearance,"maximum_penetration_m":max(0.0,-clearance),"time_of_minimum_clearance_s":time,"collision":clearance<0}


def _structure_response(s: Scenario, *, wind: list[float], temperature: float, gust_multiplier: float, stiffness_scale_override: float=1.0) -> dict[str, Any]:
    scales=temperature_scales(s.environment,temperature); env=s.environment; structure=s.structure
    density=float(env["air_density_kg_per_m3"])*scales["air_density"]
    wind_eff=[float(x)*gust_multiplier for x in wind]
    area=float(env["body_reference_area_m2"])+float(env["cable_diameter_m"])*float(env["exposed_cable_length_each_m"])*int(env["number_of_cables"])*float(env["cable_drag_coefficient"])/float(env["body_drag_coefficient"])
    drag=drag_force(wind_eff,density,float(env["body_drag_coefficient"]),area)
    kscale=scales["structure_stiffness"]*stiffness_scale_override
    kw=float(structure["wall_normal_stiffness_n_per_m"])*kscale; cw=float(structure["wall_normal_damping_n_s_per_m"])
    km=float(structure["mount_vertical_stiffness_n_per_m"])*kscale; cm=float(structure["mount_vertical_damping_n_s_per_m"])
    kx=float(structure["crossbar_equalizing_stiffness_n_per_m"])*kscale; cx=float(structure["crossbar_equalizing_damping_n_s_per_m"])
    kl=float(structure["lateral_body_stiffness_n_per_m"])*kscale; cl=float(structure["lateral_body_damping_n_s_per_m"])
    mw=float(structure["wall_effective_mass_kg"]); mm=float(structure["left_mount_effective_mass_kg"]); mb=float(structure["body_mass_kg"])
    first=s.motion_history[0]; q=[(float(first["wall_normal_n"])+max(0.0,drag["force_n"][2]))/kw,float(first["left_tension_n"])/km,float(first["right_tension_n"])/km,0.0]; v=[0.0]*4
    maxima=[abs(x) for x in q]; max_force_residual=0.0; samples=[]; previous_time=float(first["elapsed_i2_2c_s"])
    for index,row in enumerate(s.motion_history[1:],1):
        target_time=float(row["elapsed_i2_2c_s"]); interval=target_time-previous_time
        if interval<=0: continue
        fw=float(row["wall_normal_n"])+max(0.0,drag["force_n"][2]); fl=float(row["left_tension_n"]); fr=float(row["right_tension_n"]); flat=drag["force_n"][0]
        substeps=max(1,int(math.ceil(interval/0.001))); dt=interval/substeps
        def accelerations(qv,vv):
            return [(fw-cw*vv[0]-kw*qv[0])/mw,(fl-cm*vv[1]-km*qv[1]-cx*(vv[1]-vv[2])-kx*(qv[1]-qv[2]))/mm,(fr-cm*vv[2]-km*qv[2]-cx*(vv[2]-vv[1])-kx*(qv[2]-qv[1]))/mm,(flat-cl*vv[3]-kl*qv[3])/mb]
        for _ in range(substeps):
            # Vector RK4 for four independent/cross-coupled modal coordinates.
            def deriv(qv,vv): return vv,accelerations(qv,vv)
            aq1,av1=deriv(q,v)
            q2=[q[i]+0.5*dt*aq1[i] for i in range(4)]; v2=[v[i]+0.5*dt*av1[i] for i in range(4)]; aq2,av2=deriv(q2,v2)
            q3=[q[i]+0.5*dt*aq2[i] for i in range(4)]; v3=[v[i]+0.5*dt*av2[i] for i in range(4)]; aq3,av3=deriv(q3,v3)
            q4=[q[i]+dt*aq3[i] for i in range(4)]; v4=[v[i]+dt*av3[i] for i in range(4)]; aq4,av4=deriv(q4,v4)
            q=[q[i]+dt*(aq1[i]+2*aq2[i]+2*aq3[i]+aq4[i])/6 for i in range(4)]; v=[v[i]+dt*(av1[i]+2*av2[i]+2*av3[i]+av4[i])/6 for i in range(4)]
        a=accelerations(q,v)
        residuals=[mw*a[0]+cw*v[0]+kw*q[0]-fw,mm*a[1]+cm*v[1]+km*q[1]+cx*(v[1]-v[2])+kx*(q[1]-q[2])-fl,mm*a[2]+cm*v[2]+km*q[2]+cx*(v[2]-v[1])+kx*(q[2]-q[1])-fr,mb*a[3]+cl*v[3]+kl*q[3]-flat]
        max_force_residual=max(max_force_residual,max(abs(x) for x in residuals)); maxima=[max(maxima[i],abs(q[i])) for i in range(4)]
        if index%max(1,len(s.motion_history)//150)==0: samples.append({"time_s":target_time,"wall_deflection_m":q[0],"left_mount_deflection_m":q[1],"right_mount_deflection_m":q[2],"lateral_displacement_m":q[3],"wind_force_n":drag["force_n"]})
        previous_time=target_time
    return {"temperature_deg_c":temperature,"wind_m_per_s":wind_eff,"property_scales":scales,"drag":drag,"maximum_wall_deflection_m":maxima[0],"maximum_left_mount_deflection_m":maxima[1],"maximum_right_mount_deflection_m":maxima[2],"maximum_lateral_displacement_m":maxima[3],"maximum_force_residual_n":max_force_residual,"wall_force_utilization":max(float(row["wall_normal_n"])+max(0.0,drag["force_n"][2]) for row in s.motion_history)/float(structure["wall_force_capacity_n"]),"left_mount_force_utilization":max(float(row["left_tension_n"]) for row in s.motion_history)/float(structure["mount_force_capacity_each_n"]),"right_mount_force_utilization":max(float(row["right_tension_n"]) for row in s.motion_history)/float(structure["mount_force_capacity_each_n"]),"samples":samples}


def analyze(s: Scenario) -> tuple[dict[str, Any],dict[str,bool]]:
    b=s.benchmarks
    sdof=sdof_free_response(mass=float(b["sdof_mass_kg"]),stiffness=float(b["sdof_stiffness_n_per_m"]),damping_ratio=float(b["sdof_damping_ratio"]),initial_velocity=float(b["sdof_initial_velocity_m_per_s"]),duration=float(b["sdof_duration_s"]),dt=float(b["time_step_s"]))
    sdof_fine=sdof_free_response(mass=float(b["sdof_mass_kg"]),stiffness=float(b["sdof_stiffness_n_per_m"]),damping_ratio=float(b["sdof_damping_ratio"]),initial_velocity=float(b["sdof_initial_velocity_m_per_s"]),duration=float(b["sdof_duration_s"]),dt=float(b["refined_time_step_s"]))
    impact=linear_impact_reference(mass=float(b["linear_contact_mass_kg"]),stiffness=float(b["linear_contact_stiffness_n_per_m"]),damping_ratio=float(b["linear_contact_damping_ratio"]),impact_speed=float(b["linear_contact_impact_speed_m_per_s"]),dt=float(b["time_step_s"]))
    impact_fine=linear_impact_reference(mass=float(b["linear_contact_mass_kg"]),stiffness=float(b["linear_contact_stiffness_n_per_m"]),damping_ratio=float(b["linear_contact_damping_ratio"]),impact_speed=float(b["linear_contact_impact_speed_m_per_s"]),dt=float(b["refined_time_step_s"]))
    cases={name:_structure_response(s,wind=row["wind_m_per_s"],temperature=float(row["temperature_deg_c"]),gust_multiplier=float(row["gust_multiplier"])) for name,row in s.raw["cases"].items()}
    sensitivity={}
    for wind in s.raw["sensitivity"]["wind_speeds_m_per_s"]:
        for temp in s.raw["sensitivity"]["temperatures_deg_c"]:
            for stiffness in s.raw["sensitivity"]["structure_stiffness_scales"]:
                name=f"wind_{float(wind):.1f}_temp_{float(temp):.1f}_stiff_{float(stiffness):.1f}"
                result=_structure_response(s,wind=[float(wind),0.0,0.0],temperature=float(temp),gust_multiplier=1.0,stiffness_scale_override=float(stiffness)); result.pop("samples",None); sensitivity[name]=result
    contacts=s.contacts
    nominal_obstacle=obstacle_clearance(s.motion_history,contacts["nominal_obstacle_center_m"],float(contacts["obstacle_radius_m"]),float(contacts["body_collision_radius_m"]))
    collision_obstacle=obstacle_clearance(s.motion_history,contacts["collision_obstacle_center_m"],float(contacts["obstacle_radius_m"]),float(contacts["body_collision_radius_m"]))
    minimum_ground_clearance=min(float(row["com_m"][1])-float(contacts["body_lower_extent_from_com_m"])-float(contacts["ground_plane_y_m"]) for row in s.motion_history)
    maximum_wall_penetration=max(0.0,max(float(row["com_m"][2])+float(contacts["body_forward_extent_from_com_m"])-float(contacts["wall_plane_z_m"]) for row in s.motion_history))
    contact_examples={"separated":penalty_contact(penetration_m=0,normal_speed_m_per_s=-1,tangential_velocity_m_per_s=[1,0,0],normal_stiffness=float(contacts["normal_stiffness_n_per_m"]),normal_damping=float(contacts["normal_damping_n_s_per_m"]),tangential_damping=float(contacts["tangential_damping_n_s_per_m"]),friction_coefficient=float(contacts["friction_coefficient"])),"sliding":penalty_contact(penetration_m=0.005,normal_speed_m_per_s=0,tangential_velocity_m_per_s=[2,0,0],normal_stiffness=float(contacts["normal_stiffness_n_per_m"]),normal_damping=float(contacts["normal_damping_n_s_per_m"]),tangential_damping=float(contacts["tangential_damping_n_s_per_m"]),friction_coefficient=float(contacts["friction_coefficient"]))}
    audit={"boundary":{"simulation_only":True,"combined_continuous_integrator":False,"support_release_authorized":False},"dependencies":{"stage10b_status":s.stage10b_checkpoint["status"],"stage_a6_status":s.stage_a6_checkpoint["status"]},"sdof_benchmark":sdof,"sdof_refined":sdof_fine,"linear_impact_benchmark":impact,"linear_impact_refined":impact_fine,"environment_cases":cases,"sensitivity_cases":sensitivity,"external_contacts":{"nominal_obstacle":nominal_obstacle,"collision_obstacle":collision_obstacle,"minimum_ground_clearance_m":minimum_ground_clearance,"maximum_wall_penetration_m":maximum_wall_penetration,"examples":contact_examples}}
    g=s.gates; plus=cases["crosswind_plus_12mps_20c"]; minus=cases["crosswind_minus_12mps_20c"]; still=cases["still_air_20c"]; gust=cases["crosswind_gust_18mps_20c"]; cold=cases["crosswind_plus_12mps_cold"]; hot=cases["crosswind_plus_12mps_hot"]
    acceptance={
        "stage10b_and_a6_dependencies_are_fresh_integrity_checked_and_passed":s.stage10b_checkpoint["status"].startswith("STAGE_10B_") and s.stage_a6_checkpoint["status"].startswith("STAGE_A6_"),
        "stage11a_remains_reduced_simulation_only_without_support_release":not audit["boundary"]["combined_continuous_integrator"] and not audit["boundary"]["support_release_authorized"] and not s.raw["hardware_predictive"],
        "drag_vector_matches_closed_form_and_zero_relative_air_is_zero":max(abs(row["drag"]["identity_residual_n"]) for row in cases.values())<=g["maximum_wind_force_identity_residual_n"] and still["drag"]["magnitude_n"]==0,
        "drag_scales_with_speed_squared_and_opposes_relative_body_motion":abs(gust["drag"]["magnitude_n"]/plus["drag"]["magnitude_n"]-2.25)<=1e-12 and plus["drag"]["force_n"][0]>0 and minus["drag"]["force_n"][0]<0,
        "positive_and_negative_crosswind_are_scalar_mirrors":abs(plus["maximum_lateral_displacement_m"]-minus["maximum_lateral_displacement_m"])<=1e-12,
        "temperature_property_scales_are_bounded_finite_and_directional":cold["property_scales"]["structure_stiffness"]>hot["property_scales"]["structure_stiffness"] and all(float(s.environment["minimum_property_scale"])<=value<=float(s.environment["maximum_property_scale"]) for row in cases.values() for value in row["property_scales"].values()),
        "sdof_rk4_matches_closed_form_and_never_creates_energy":sdof["maximum_analytic_displacement_error_m"]<=g["maximum_sdof_analytic_displacement_error_m"] and sdof["maximum_step_energy_increase_j"]<=1e-12,
        "sdof_half_step_refinement_is_bounded":abs(sdof["final_displacement_m"]-sdof_fine["final_displacement_m"])<=g["maximum_sdof_refinement_difference_m"],
        "linear_impact_restitution_matches_closed_form":impact["restitution_error"]<=g["maximum_contact_restitution_error"] and abs(impact["energy_residual_j"])<=1e-3 and abs(impact["momentum_residual_n_s"])<=1e-3,
        "linear_impact_half_step_refinement_is_bounded":abs(impact["simulated_restitution"]-impact_fine["simulated_restitution"])<=g["maximum_contact_refinement_difference"],
        "reduced_structure_force_equations_close":max(row["maximum_force_residual_n"] for row in cases.values())<=g["maximum_structure_force_residual_n"],
        "all_environment_cases_remain_inside_declared_deflection_and_load_screens":all(row["maximum_wall_deflection_m"]<=float(s.structure["maximum_wall_deflection_m"]) and max(row["maximum_left_mount_deflection_m"],row["maximum_right_mount_deflection_m"])<=float(s.structure["maximum_mount_deflection_m"]) and row["maximum_lateral_displacement_m"]<=float(s.structure["maximum_lateral_displacement_m"]) and max(row["wall_force_utilization"],row["left_mount_force_utilization"],row["right_mount_force_utilization"])<=1 for row in cases.values()),
        "wind_and_temperature_perturb_structure_in_expected_directions":gust["maximum_lateral_displacement_m"]>plus["maximum_lateral_displacement_m"]>still["maximum_lateral_displacement_m"] and hot["maximum_left_mount_deflection_m"]>cold["maximum_left_mount_deflection_m"] and cold["maximum_lateral_displacement_m"]>hot["maximum_lateral_displacement_m"],
        "symmetric_loads_keep_left_and_right_mount_responses_nearly_equal":max(abs(row["maximum_left_mount_deflection_m"]-row["maximum_right_mount_deflection_m"]) for row in cases.values())<=1e-7,
        "penalty_contact_is_unilateral_and_friction_limited":contact_examples["separated"]["normal_force_n"]==0 and contact_examples["separated"]["friction_magnitude_n"]==0 and contact_examples["sliding"]["friction_capacity_residual_n"]<=1e-12,
        "nominal_obstacle_clears_and_collision_variant_is_detected":nominal_obstacle["maximum_penetration_m"]<=g["maximum_nominal_obstacle_penetration_m"] and collision_obstacle["collision"],
        "supported_motion_remains_above_ground_and_in_wall_contact":minimum_ground_clearance>0 and maximum_wall_penetration>0 and max(float(row["wall_normal_n"]) for row in s.motion_history)>0,
        "all_18_wind_temperature_stiffness_sensitivities_are_finite":len(sensitivity)==int(g["required_sensitivity_case_count"]) and all(math.isfinite(value) for row in sensitivity.values() for value in (row["maximum_wall_deflection_m"],row["maximum_left_mount_deflection_m"],row["maximum_right_mount_deflection_m"],row["maximum_lateral_displacement_m"],row["maximum_force_residual_n"])),
        "environment_structure_and_contact_values_remain_provisional_not_validation":"environment_and_structure_states_inside_the_inherited_26_state_integrator" in s.not_modeled and not s.raw["hardware_predictive"],
    }
    return audit,acceptance


def compact_audit(audit: dict[str,Any]) -> dict[str,Any]:
    result=deepcopy(audit); result["sdof_benchmark"].pop("samples",None); result["sdof_refined"].pop("samples",None)
    for row in result["environment_cases"].values(): row.pop("samples",None)
    return result


def seal_checkpoint(s: Scenario,audit: dict[str,Any],acceptance: dict[str,bool]) -> dict[str,Any] | None:
    if not acceptance or not all(acceptance.values()): return None
    document={"schema_version":1,"status":"STAGE_11A_ENVIRONMENT_STRUCTURE_CONTACTS_PASSED","acceptance_evaluated":True,"hardware_predictive":False,"motion_authorized":False,"support_release_authorized":False,"combined_continuous_integrator":False,"provenance":{"scenario_sha256":_sha(s.source_path),"model_sha256":_sha(Path(__file__).resolve()),**{name+"_sha256":_sha(path) for name,path in s.dependency_paths.items()},"stage10b_integrity_sha256":s.stage10b_checkpoint["integrity_sha256"],"stage_a6_integrity_sha256":s.stage_a6_checkpoint["integrity_sha256"]},"boundary_summary":{"maximum_nominal_wall_deflection_m":max(row["maximum_wall_deflection_m"] for row in audit["environment_cases"].values()),"maximum_nominal_mount_deflection_m":max(max(row["maximum_left_mount_deflection_m"],row["maximum_right_mount_deflection_m"]) for row in audit["environment_cases"].values()),"maximum_crosswind_displacement_m":audit["environment_cases"]["crosswind_gust_18mps_20c"]["maximum_lateral_displacement_m"],"minimum_ground_clearance_m":audit["external_contacts"]["minimum_ground_clearance_m"],"nominal_obstacle_clearance_m":audit["external_contacts"]["nominal_obstacle"]["minimum_clearance_m"]},"acceptance":dict(acceptance),"not_modeled":list(s.not_modeled)}; document["integrity_sha256"]=_integrity(document); return document


__all__=["Stage11AError","Scenario","load_scenario","temperature_scales","drag_force","sdof_free_response","linear_impact_reference","penalty_contact","obstacle_clearance","analyze","compact_audit","seal_checkpoint","_integrity","_sha"]
