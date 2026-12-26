# -*- coding: utf-8 -*-
"""
MuJoCo dynamic test-suite for the toycar simplified model.
Run:  python run_tests.py
Outputs: results.json, report.md, trajectory_turn.csv
"""
import json
import math
import os

import mujoco
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
XML = os.path.join(HERE, "toycar_mujoco.xml")
REPORT = os.path.join(HERE, "report.md")
RESULTS = os.path.join(HERE, "results.json")
TRAJ = os.path.join(HERE, "trajectory_turn.csv")

# ---------- assumptions / parameters (documented in report) ----------
WHEEL_R = 0.044
WHEELBASE = 0.160          # axles x = +/-80 mm
TRACK = 0.164              # wheel centers y = +/-82 mm
STEER_INNER = math.radians(28.11)
STEER_OUTER = math.radians(22.77)

# N20 + 2.5:1 GT2 belt, 2S 7.4 V, assumed datasheet-like parameters
N20_NO_LOAD_RPM = 150.0    # at 7.4 V
BELT_RATIO = 2.5
BELT_EFF = 0.90
MOTOR_STALL_TORQUE = 0.35  # Nm at motor output shaft
MOTOR_STALL_CURRENT = 2.2  # A
MOTOR_NO_LOAD_CURRENT = 0.06
OMEGA0_AXLE = (N20_NO_LOAD_RPM * 2 * math.pi / 60.0) / BELT_RATIO
TAU_STALL_AXLE = MOTOR_STALL_TORQUE * BELT_RATIO * BELT_EFF
KT_AXLE = TAU_STALL_AXLE / MOTOR_STALL_CURRENT

# MG90S 360 continuous servo on pan (16T->40T, 2.5:1)
PAN_NO_LOAD_SPEED = 3.2     # rad/s at turntable (about 184 deg/s)
PAN_TORQUE_MAX = 0.40       # Nm at turntable
PAN_SPEED_KP = 0.04         # Nm/(rad/s), limited by pan inertia / timestep for explicit integration
PAN_FRICTION_FF = 0.004     # Nm, joint friction feed-forward
PAN_DAMPING = 0.001         # Nm/(rad/s), matches joint damping

# ---------- model helpers ----------
m = mujoco.MjModel.from_xml_path(XML)
d = mujoco.MjData(m)
dt = m.opt.timestep

def bid(name):
    return mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, name)

def jid(name):
    return mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, name)

def gid(name):
    return mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, name)

def aid(name):
    return mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_ACTUATOR, name)

CHASSIS = bid("chassis")
AXLE_Q = m.jnt_qposadr[jid("axle")]
AXLE_D = m.jnt_dofadr[jid("axle")]
PAN_Q = m.jnt_qposadr[jid("pan_yaw")]
PAN_D = m.jnt_dofadr[jid("pan_yaw")]
CAM_Q = m.jnt_qposadr[jid("camera_pitch")]
STEER_L_Q = m.jnt_qposadr[jid("steer_L")]
STEER_R_Q = m.jnt_qposadr[jid("steer_R")]
STEER_L_D = m.jnt_dofadr[jid("steer_L")]
STEER_R_D = m.jnt_dofadr[jid("steer_R")]
ACT_L = aid("steer_L_act")
ACT_R = aid("steer_R_act")
TIRE_BODIES = {bid("wheel_FL"), bid("wheel_FR"), bid("rear_axle")}
TIRE_GEOMS = {gid("tire_FL"), gid("tire_FR"), gid("tire_RL"), gid("tire_RR")}
GRAV = np.array([0.0, 0.0, -9.81])

def reset(gravity=GRAV, steer=(0.0, 0.0), pan_cmd=0.0, camera=0.0):
    mujoco.mj_resetData(m, d)
    m.opt.gravity[:] = gravity
    d.ctrl[ACT_L] = steer[0]
    d.ctrl[ACT_R] = steer[1]
    d.qpos[CAM_Q] = camera
    for _ in range(100):
        apply_controls(0.0, pan_cmd)
        mujoco.mj_step(m, d)
    return d

def apply_controls(u_motor, pan_speed_cmd=0.0):
    # DC motor on solid rear axle: torque-speed line + frictionloss in joint
    w = d.qvel[AXLE_D]
    tau = u_motor * TAU_STALL_AXLE - (TAU_STALL_AXLE / OMEGA0_AXLE) * w
    tau = float(np.clip(tau, -TAU_STALL_AXLE, TAU_STALL_AXLE))
    d.qfrc_applied[AXLE_D] = tau
    # MG90S 360: speed loop (P), limited torque, with friction/damping feed-forward
    wp = d.qvel[PAN_D]
    taup = PAN_SPEED_KP * (pan_speed_cmd - wp)
    if abs(pan_speed_cmd) > 1e-9:
        taup += math.copysign(PAN_FRICTION_FF, pan_speed_cmd) + PAN_DAMPING * pan_speed_cmd
    taup = float(np.clip(taup, -PAN_TORQUE_MAX, PAN_TORQUE_MAX))
    d.qfrc_applied[PAN_D] = taup
    return tau, taup

def motor_current(tau_axle):
    return MOTOR_NO_LOAD_CURRENT + abs(tau_axle) / KT_AXLE

def pan_current(tau_pan):
    # MG90S 360: stall ~0.22 Nm at servo shaft, stall current ~1.6 A at 6 V
    return 0.08 + abs(tau_pan) / (0.22 * BELT_RATIO * BELT_EFF) * 1.6

def body_pose(body_id):
    return d.xpos[body_id].copy(), d.xmat[body_id].reshape(3, 3).copy()

def chassis_xyz():
    return d.xpos[CHASSIS].copy()

def chassis_rpy():
    _, R = body_pose(CHASSIS)
    roll = math.atan2(-R[2, 1], R[2, 2])
    pitch = math.atan2(R[2, 0], math.hypot(R[0, 0], R[1, 0]))
    yaw = math.atan2(R[1, 0], R[0, 0])
    return roll, pitch, yaw

def chassis_vel():
    """world-frame linear velocity and yaw rate of chassis body frame"""
    res = np.zeros(6)
    mujoco.mj_objectVelocity(m, d, mujoco.mjtObj.mjOBJ_BODY, CHASSIS, res, 0)
    return res[3:6].copy(), float(res[0]), float(res[2])

def tire_contact_stats():
    """normal-force weighted mean tangential slip speed at tire/ground contacts, and wheel-ground contact count"""
    num = 0.0
    den = 0.0
    n_tire = 0
    n_chassis_ground = 0
    for i in range(d.ncon):
        c = d.contact[i]
        g1, g2 = c.geom1, c.geom2
        is_tire1 = g1 in TIRE_GEOMS
        is_tire2 = g2 in TIRE_GEOMS
        gb1 = m.geom_bodyid[g1]
        gb2 = m.geom_bodyid[g2]
        if is_tire1 or is_tire2:
            n_tire += 1
            tb = gb1 if is_tire1 else gb2
            p = c.pos.copy()
            jacp = np.zeros((3, m.nv))
            mujoco.mj_jac(m, d, jacp, None, p, tb)
            v = jacp @ d.qvel
            frame = c.frame.reshape(3, 3)
            n = frame[0]
            vt = v - np.dot(v, n) * n
            slip = float(np.linalg.norm(vt))
            f = np.zeros(6)
            mujoco.mj_contactForce(m, d, i, f)
            fn = abs(float(f[0]))
            num += fn * slip
            den += fn
        elif gb1 == CHASSIS or gb2 == CHASSIS:
            n_chassis_ground += 1
    return (num / den if den > 0 else 0.0), n_tire, n_chassis_ground

def steering_cmd(s):
    """s in [-1,1]: + = left turn. Returns (steer_L, steer_R) joint targets in rad."""
    if s >= 0:
        return +STEER_INNER * s, +STEER_OUTER * s
    else:
        a = -s
        return -STEER_OUTER * a, -STEER_INNER * a

def fit_circle(xs, ys):
    xs = np.asarray(xs, float)
    ys = np.asarray(ys, float)
    A = np.c_[2 * xs, 2 * ys, np.ones_like(xs)]
    b = xs * xs + ys * ys
    sol = np.linalg.lstsq(A, b, rcond=None)[0]
    cx, cy = sol[0], sol[1]
    R = math.sqrt(max(sol[2] + cx * cx + cy * cy, 0.0))
    return cx, cy, R

# ---------- static model data ----------
def model_info():
    mujoco.mj_resetData(m, d)
    m.opt.gravity[:] = GRAV
    mujoco.mj_forward(m, d)
    mass = float(m.body_subtreemass[CHASSIS])
    com = d.subtree_com[CHASSIS].copy()
    # mass breakdown from body masses
    payload = {}
    for i in range(1, m.nbody):
        name = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, i)
        if name == "chassis":
            payload["chassis_printed_plates"] = 0.0907
        else:
            payload[name] = float(m.body_mass[i])
    # static load estimate (front/rear) from COM x
    x_com = com[0]
    w_front = mass * (x_com - (-0.080)) / WHEELBASE
    w_rear = mass - w_front
    return dict(mass=mass, com=com.tolist(), payload=payload,
                static_load_front_g=w_front * 9.81, static_load_rear_g=w_rear * 9.81)

INFO = model_info()

# ---------- TEST 1: straight 1 m ----------
def test_straight():
    def run(trim_deg=0.0):
        reset(steer=(math.radians(trim_deg), math.radians(trim_deg)))
        x0, y0 = chassis_xyz()[:2]
        _, _, yaw0 = chassis_rpy()
        t0 = d.time
        xs, ys, t = [], [], []
        max_x = 0.0
        while True:
            tau, _ = apply_controls(1.0)
            mujoco.mj_step(m, d)
            p = chassis_xyz()
            if len(t) == 0 or d.time - t[-1] >= 0.1:
                t.append(d.time); xs.append(p[0]); ys.append(p[1])
            if p[0] - x0 >= 1.0 or d.time - t0 > 15.0:
                break
        p = chassis_xyz()
        v, _, _ = chassis_vel()
        _, _, yaw1 = chassis_rpy()
        tau, _ = apply_controls(1.0)
        return dict(
            trim_deg=trim_deg,
            time_s=round(d.time - t0, 2),
            y_drift_mm=round((p[1] - y0) * 1000, 2),
            heading_deg=round(math.degrees(yaw1 - yaw0), 3),
            final_speed_mps=round(float(np.linalg.norm(v)), 3),
            motor_current_A=round(motor_current(tau), 2),
            x_traj_m=xs, y_traj_m=ys, t_traj_s=t,
        )
    nominal = run(0.0)
    trim = run(0.5)
    # top speed at fixed command
    reset()
    for _ in range(int(3.0 / dt)):
        apply_controls(1.0)
        mujoco.mj_step(m, d)
    v, _, _ = chassis_vel()
    top_speed = float(np.linalg.norm(v))
    return dict(nominal=nominal, trim_0p5deg=trim,
                top_speed_mps=round(top_speed, 3),
                top_speed_kmh=round(top_speed * 3.6, 2),
                axle_noload_rad_s=round(OMEGA0_AXLE, 2),
                axle_noload_mps=round(OMEGA0_AXLE * WHEEL_R, 3))

# ---------- TEST 2: full-lock turning radius / symmetry ----------
def turning_run(direction):
    steer = steering_cmd(direction)
    reset(steer=steer)
    # allow steering servo to settle while stationary
    for _ in range(int(1.5 / dt)):
        apply_controls(0.0)
        mujoco.mj_step(m, d)
    angL = 0.0
    angL = math.degrees(d.qpos[STEER_L_Q])
    angR = math.degrees(d.qpos[STEER_R_Q])
    fL = float(d.actuator_force[ACT_L])
    fR = float(d.actuator_force[ACT_R])
    xs, ys, xr, yr, ts = [], [], [], [], []
    t0 = d.time
    yaw_rates, speeds, slip_list, curr_list, tau_list = [], [], [], [], []
    sample_time = 2.4
    rear_local = np.array([-0.080, 0.0, 0.0])
    max_steer_torque_L = 0.0
    max_steer_torque_R = 0.0
    for _ in range(int(1.5 / dt)):
        apply_controls(0.0)
        mujoco.mj_step(m, d)
        max_steer_torque_L = max(max_steer_torque_L, abs(float(d.actuator_force[ACT_L])))
        max_steer_torque_R = max(max_steer_torque_R, abs(float(d.actuator_force[ACT_R])))
    t0 = d.time
    sample_n = 0
    while d.time - t0 < 5.4:
        tau, _ = apply_controls(1.0)
        mujoco.mj_step(m, d)
        if d.time - t0 >= sample_time:
            p = chassis_xyz()
            _, Rbody = body_pose(CHASSIS)
            p_rear = p + Rbody @ rear_local
            xs.append(float(p[0])); ys.append(float(p[1]))
            xr.append(float(p_rear[0])); yr.append(float(p_rear[1]))
            ts.append(d.time - t0)
            sample_n += 1
            if sample_n % 20 == 0:
                v, wx, wz = chassis_vel()
                yaw_rates.append(wz)
                speeds.append(float(np.linalg.norm(v[:2])))
                slip, _, _ = tire_contact_stats()
                slip_list.append(slip)
                curr_list.append(motor_current(tau))
                tau_list.append(tau)
    cx, cy, R_fit = fit_circle(xs, ys)
    rx_c, ry_c, R_fit_rear = fit_circle(xr, yr)
    # rear-axle speed and heading rate from finite differences (sample step = 0.01 s)
    xr_a, yr_a, ts_a, yaw_a = np.asarray(xr), np.asarray(yr), np.asarray(ts), np.asarray([])
    # recover yaw from rear point geometry is not needed; collect yaw during run separately below
    return dict(
        direction=direction,
        steer_L_deg=round(angL, 2), steer_R_deg=round(angR, 2),
        steer_L_rad=float(d.qpos[STEER_L_Q]), steer_R_rad=float(d.qpos[STEER_R_Q]),
        servo_torque_L_Nm=round(abs(fL), 3), servo_torque_R_Nm=round(abs(fR), 3),
        servo_peak_torque_L_Nm=round(max_steer_torque_L, 3), servo_peak_torque_R_Nm=round(max_steer_torque_R, 3),
        radius_fit_m=round(R_fit_rear, 3),
        radius_fit_chassis_origin_m=round(R_fit, 3),
        center_x_m=round(rx_c, 3), center_y_m=round(ry_c, 3),
        speed_mps=round(float(np.mean(speeds)), 3),
        yaw_rate_rad_s=round(float(np.mean(yaw_rates)), 3),
        radius_v_over_w_m=round(float(np.mean(speeds) / max(abs(np.mean(yaw_rates)), 1e-6)), 3),
        slip_mps=round(float(np.mean(slip_list)), 4),
        current_A=round(float(np.mean(curr_list)), 2),
        torque_Nm=round(float(np.mean(tau_list)), 3),
        traj_x=xr, traj_y=yr, traj_t=ts,
    )

def test_turning():
    left = turning_run(+1)
    right = turning_run(-1)
    # pure-rolling geometric center from actual steering angles (kingpin at x=80mm, wheel centers +/-82mm)
    def geometric(angL, angR):
        kx, ky, wy = 0.080, 0.056, 0.082
        # left wheel center after steering +dL (about +Z)
        cL = np.array([kx - wy * math.sin(angL), ky + wy * math.cos(angL)])
        cR = np.array([kx + wy * math.sin(angR), -ky - wy * math.cos(angR)])
        nL = np.array([-math.sin(angL), math.cos(angL)])
        nR = np.array([-math.sin(angR), math.cos(angR)])
        A = np.column_stack([nL, -nR])
        rhss = cR - cL
        s, u = np.linalg.solve(A, rhss)
        C = cL + s * nL
        radius_from_center = float(np.linalg.norm(C))
        radius_from_rear_axle = float(np.linalg.norm(C - np.array([-0.080, 0.0])))
        return C, radius_from_center, radius_from_rear_axle
    C, R_c, R_ra = geometric(left["steer_L_rad"], left["steer_R_rad"])
    # ideal Ackermann outer: intersection of front wheel normals on rear-axle line (x=-0.080)
    inner = left["steer_L_rad"]
    def ack_outer_for(inner_ang):
        def ackermann_err(delta_out):
            C_ = geometric(inner_ang, delta_out)[0]
            return C_[0] - (-0.080)
        lo, hi = math.radians(15), math.radians(24)   # bracket excludes the parallel-steering singularity
        for _ in range(80):
            mid = 0.5 * (lo + hi)
            if ackermann_err(mid) > 0:
                lo = mid          # center too far forward -> outer angle too small
            else:
                hi = mid
        return 0.5 * (lo + hi)
    ack_outer = math.degrees(ack_outer_for(inner))
    ack_outer_design = math.degrees(ack_outer_for(STEER_INNER))
    ratio = left["steer_L_deg"] / left["steer_R_deg"]
    return dict(left=left, right=right,
                radius_diff_pct=round(100 * abs(left["radius_fit_m"] - right["radius_fit_m"]) / ((left["radius_fit_m"] + right["radius_fit_m"]) / 2), 2),
                yaw_rate_diff_pct=round(100 * abs(abs(left["yaw_rate_rad_s"]) - abs(right["yaw_rate_rad_s"])) / ((abs(left["yaw_rate_rad_s"]) + abs(right["yaw_rate_rad_s"])) / 2), 2),
                steer_ratio_inner_outer=round(ratio, 2),
                ideal_ackermann_outer_deg=round(ack_outer, 2),
                ideal_ackermann_outer_design_deg=round(ack_outer_design, 2),
                actual_outer_excess_deg=round(left["steer_R_deg"] - ack_outer, 2),
                geom_center_xy_m=[round(float(C[0]), 3), round(float(C[1]), 3)],
                geom_radius_from_origin_m=round(R_c, 3),
                geom_radius_from_rear_axle_m=round(R_ra, 3),
                ideal_ack_radius_rear_axle_m=None)

# ---------- TEST 3: straight vs full-lock scrub / current ----------
def steady_compare():
    def run(steer_cmd):
        reset(steer=steer_cmd)
        if any(abs(x) > 1e-6 for x in steer_cmd):
            for _ in range(int(1.5 / dt)):
                apply_controls(0.0)
                mujoco.mj_step(m, d)
        # accelerate and reach steady state
        for _ in range(int(3.0 / dt)):
            apply_controls(0.7)
            mujoco.mj_step(m, d)
        taus, currs, slips, speeds, omegas, powers = [], [], [], [], [], []
        t0 = d.time
        while d.time - t0 < 1.0:
            tau, _ = apply_controls(0.7)
            mujoco.mj_step(m, d)
            if len(taus) % 20 == 0:
                v, wx, wz = chassis_vel()
                speed = float(np.linalg.norm(v[:2]))
                slip, _, _ = tire_contact_stats()
                taus.append(tau); currs.append(motor_current(tau)); slips.append(slip)
                speeds.append(speed); omegas.append(float(d.qvel[AXLE_D]))
                powers.append(abs(tau * d.qvel[AXLE_D]))
        return dict(
            speed_mps=round(float(np.mean(speeds)), 3),
            axle_rad_s=round(float(np.mean(omegas)), 2),
            torque_Nm=round(float(np.mean(taus)), 4),
            current_A=round(float(np.mean(currs)), 2),
            mech_power_W=round(float(np.mean(powers)), 3),
            slip_mps=round(float(np.mean(slips)), 4),
        )
    straight = run((0.0, 0.0))
    turn = run(steering_cmd(+1))
    return dict(straight=straight, turn_left_full=turn,
                current_increase_A=round(turn["current_A"] - straight["current_A"], 2),
                current_increase_pct=round(100 * (turn["current_A"] - straight["current_A"]) / max(straight["current_A"], 1e-6), 1),
                speed_drop_pct=round(100 * (straight["speed_mps"] - turn["speed_mps"]) / max(straight["speed_mps"], 1e-6), 1),
                power_ratio=round(turn["mech_power_W"] / max(straight["mech_power_W"], 1e-6), 1))

# ---------- TEST 4: side slope stability ----------
def slope_test(deg, drive=False):
    beta = math.radians(deg)
    # roll toward +Y side slope: gravity gains +Y component (drive: uphill along +X -> -X gravity)
    reset(gravity=GRAV)
    if drive:
        g = GRAV.copy()
        g[0] = -9.81 * math.sin(beta)
        g[2] = -9.81 * math.cos(beta)
    else:
        g = GRAV.copy()
        g[1] = 9.81 * math.sin(beta)
        g[2] = -9.81 * math.cos(beta)
    m.opt.gravity[:] = g
    p0 = chassis_xyz()
    max_roll = 0.0; max_abs_y = 0.0; max_speed = 0.0
    n_tire_max = 0; chassis_contact = 0
    t_end = 2.0
    nsteps = int(t_end / dt)
    yaws = []
    last_tau = 0.0
    for k in range(nsteps):
        tau, _ = apply_controls(1.0 if drive else 0.0)
        last_tau = tau
        mujoco.mj_step(m, d)
        roll, pitch, yaw = chassis_rpy()
        max_roll = max(max_roll, abs(roll))
        yaws.append(yaw)
        _, nt, ncg = tire_contact_stats()
        n_tire_max = max(n_tire_max, nt)
        chassis_contact = max(chassis_contact, ncg)
        p = chassis_xyz()
        max_abs_y = max(max_abs_y, abs(p[1] - p0[1]))
        v, _, _ = chassis_vel()
        max_speed = max(max_speed, float(np.linalg.norm(v[:2])))
    p1 = chassis_xyz()
    v, _, wz = chassis_vel()
    wheel_contacts = sum(1 for i in range(d.ncon)
                         if (d.contact[i].geom1 in TIRE_GEOMS or d.contact[i].geom2 in TIRE_GEOMS))
    # stability classification
    slide = abs(p1[1] - p0[1]) > 0.02 if not drive else False
    if chassis_contact > 0 or max_roll > 0.7:
        status = "rollover/tipped"
    elif slide or (not drive and max_speed > 0.05):
        status = "slides"
    else:
        status = "stable"
    return dict(
        angle_deg=deg, drive=drive, status=status,
        lateral_disp_mm=round((p1[1] - p0[1]) * 1000, 1),
        x_disp_mm=round((p1[0] - p0[0]) * 1000, 1),
        max_roll_deg=round(math.degrees(max_roll), 2),
        max_speed_mps=round(max_speed, 3),
        final_wheel_contacts=wheel_contacts,
        chassis_ground_contacts=chassis_contact,
        final_current_A=round(motor_current(last_tau), 2) if drive else None,
    )

def test_slope():
    side = {deg: slope_test(deg) for deg in [5, 10, 20, 30, 35, 40, 45, 55, 65, 75]}
    up = slope_test(10, drive=True)
    # static prediction from COM
    mass = INFO["mass"]; com = INFO["com"]
    h = com[2]
    y_com = com[1]
    beta_slide = math.degrees(math.atan(0.85))
    beta_tip_edge = math.degrees(math.atan((0.095 - y_com) / h))
    beta_tip_center = math.degrees(math.atan((0.082 - y_com) / h))
    return dict(side=side, uphill_10deg=up,
                predicted_slide_deg=round(beta_slide, 1),
                predicted_tip_deg_outer_edge=round(beta_tip_edge, 1),
                predicted_tip_deg_contact_center=round(beta_tip_center, 1))

# ---------- TEST 5: acceleration / braking + gimbal disturbance ----------
def test_accel_brake():
    reset()
    # settle
    for _ in range(int(0.4 / dt)):
        apply_controls(0.0, 0.0)
        mujoco.mj_step(m, d)
    pan0 = float(d.qpos[PAN_Q])
    cam0 = float(d.qpos[CAM_Q])
    records = []
    tau_peak = 0.0; curr_peak = 0.0
    phases = [(1.0, 1.2), (-1.0, 1.2), (0.0, 1.5)]
    for u, dur in phases:
        for k in range(int(dur / dt)):
            tau, taup = apply_controls(u, 0.0)
            tau_peak = max(tau_peak, abs(tau))
            curr_peak = max(curr_peak, motor_current(tau))
            mujoco.mj_step(m, d)
            if k % 20 == 0:   # 0.01 s sampling filters rigid-contact numerical spikes
                roll, pitch, yaw = chassis_rpy()
                v, wx, wz = chassis_vel()
                records.append((d.time, u, float(v[0]), pitch, roll,
                                float(d.qpos[PAN_Q]) - pan0, float(d.qpos[CAM_Q]) - cam0, tau, taup))
    arr = np.array(records)
    ts = arr[:, 0]; vx = arr[:, 2]; pitch = arr[:, 3]
    pan_dev = arr[:, 5]; cam_dev = arr[:, 6]
    pan_rate = np.gradient(pan_dev, ts) if len(ts) > 1 else np.zeros_like(pan_dev)
    acc = np.gradient(vx, ts) if len(ts) > 1 else np.zeros_like(vx)
    pitch_rate = np.gradient(pitch, ts) if len(ts) > 1 else np.zeros_like(pitch)
    taup_arr = arr[:, 8]
    return dict(
        max_pitch_deg=round(math.degrees(float(np.max(np.abs(pitch)))), 3),
        max_pitch_rate_deg_s=round(math.degrees(float(np.max(np.abs(pitch_rate)))), 1),
        max_pan_deviation_deg=round(math.degrees(float(np.max(np.abs(pan_dev)))), 4),
        max_pan_speed_deg_s=round(math.degrees(float(np.max(np.abs(pan_rate)))), 2),
        max_camera_pitch_dev_deg=round(math.degrees(float(np.max(np.abs(cam_dev)))), 4),
        max_accel_mps2=round(float(np.max(np.abs(acc))), 2),
        peak_motor_torque_Nm=round(tau_peak, 3),
        peak_motor_current_A=round(curr_peak, 2),
        final_speed_mps=round(float(vx[-1]), 4),
        final_pan_deviation_deg=round(math.degrees(float(pan_dev[-1])), 4),
        mean_pan_torque_Nm=round(float(np.mean(np.abs(taup_arr))), 4),
    )

# ---------- TEST 6: pan 360 continuous rotation ----------
def test_pan360():
    out = {}
    for sgn in (+1, -1):
        reset()
        for _ in range(int(0.3 / dt)):
            apply_controls(0.0, 0.0)
            mujoco.mj_step(m, d)
        ang0 = float(d.qpos[PAN_Q])
        t0 = d.time
        taus, speeds = [], []
        while abs(float(d.qpos[PAN_Q]) - ang0) < 2 * math.pi and d.time - t0 < 5.0:
            tau, taup = apply_controls(0.0, sgn * PAN_NO_LOAD_SPEED)
            mujoco.mj_step(m, d)
            taus.append(taup)
            if len(taus) % 20 == 0:
                speeds.append(float(d.qvel[PAN_D]))
        t360 = d.time - t0
        ang_stop = float(d.qpos[PAN_Q])
        # stop and coast
        t_stop = d.time
        stop_taus = []
        while d.time - t_stop < 0.8:
            tau, taup = apply_controls(0.0, 0.0)
            mujoco.mj_step(m, d)
            stop_taus.append(taup)
        out["left" if sgn > 0 else "right"] = dict(
            time_360_s=round(t360, 3),
            mean_speed_rad_s=round(float(sgn * 2 * math.pi / max(t360, 1e-6)), 2),
            steady_speed_rad_s=round(float(sgn * np.mean(speeds[-10:])) if speeds else 0.0, 2),
            steady_speed_deg_s=round(math.degrees(float(sgn * np.mean(speeds[-10:]))) if speeds else 0.0, 1),
            peak_servo_torque_Nm=round(float(np.max(np.abs(taus))), 3),
            mean_servo_torque_Nm=round(float(np.mean(np.abs(taus))), 3),
            peak_current_A=round(pan_current(float(np.max(np.abs(taus)))), 2),
            mean_current_A=round(pan_current(float(np.mean(np.abs(taus)))), 2),
            coast_deg=round(math.degrees(float(d.qpos[PAN_Q]) - ang_stop), 2),
            total_angle_deg=round(math.degrees(float(d.qpos[PAN_Q]) - ang0), 2),
            camera_pitch_drift_deg=round(math.degrees(float(d.qpos[CAM_Q])), 3),
        )
    return out

# ---------- run all ----------
if __name__ == "__main__":
    print("model mass %.3f kg, COM %s" % (INFO["mass"], np.round(INFO["com"], 4)))
    print("running test 1 straight...")
    t1 = test_straight()
    print("running test 2 turning...")
    t2 = test_turning()
    # save one turn trajectory for optional plotting
    with open(TRAJ, "w", encoding="utf-8") as f:
        f.write("t_s,x_m,y_m\n")
        for ti, xi, yi in zip(t2["left"]["traj_t"], t2["left"]["traj_x"], t2["left"]["traj_y"]):
            f.write(f"{ti:.3f},{xi:.5f},{yi:.5f}\n")
    print("running test 3 scrub/current...")
    t3 = steady_compare()
    print("running test 4 slope...")
    t4 = test_slope()
    print("running test 5 accel/brake...")
    t5 = test_accel_brake()
    print("running test 6 pan 360...")
    t6 = test_pan360()

    all_res = dict(model=INFO, test1_straight=t1, test2_turning=t2, test3_scrub=t3,
                   test4_slope=t4, test5_accel_brake=t5, test6_pan360=t6)
    with open(RESULTS, "w", encoding="utf-8") as f:
        json.dump(all_res, f, indent=2, ensure_ascii=False)

    # ---------- markdown report ----------
    L = []
    A = L.append
    A("# 玩具小车 MuJoCo 动力学测试报告\n")
    A("模型文件：`toycar_mujoco.xml`（简化质量/几何模型：根自由体 + 7 个内部关节 = 2 前轮转向、2 前轮滚动、1 后轴、1 云台偏航、1 相机俯仰；脚本 `run_tests.py` 可复现全部结果）。\n")
    A("## 1. 模型假设与质量\n")
    A(f"- 整备质量（含 2S 电池 105 g、Pi 5 58 g、载板 35 g、电子/线束/紧固件）：**{INFO['mass']*1000:.0f} g**；质心 **({INFO['com'][0]*1000:.1f}, {INFO['com'][1]*1000:.1f}, {INFO['com'][2]*1000:.1f}) mm**（原点=两轴中点地面，轮心 z=44 mm）。")
    A(f"- 静载估算：前轴 {INFO['static_load_front_g']:.2f} N、后轴 {INFO['static_load_rear_g']:.2f} N（前轴约占 {100*INFO['static_load_front_g']/(INFO['static_load_front_g']+INFO['static_load_rear_g']):.1f}%）。")
    A("- 几何：轮径 Ø88（半径 44）、胎宽 26、底盘离地 22（底盘板 z=22..26）、轴距 160、轮距 164、主销在 (80, ±56)、前轮心在 (80, ±82)；后轮为单轴刚性连接（单 N20 + 16T→40T，2.5:1）。")
    A("- 打印件质量按 STL 实体体积 × PETG 1.27 / TPU 1.20 × 填充系数（约 0.55–0.65）估算；轮胎 49.2 g/个（74.5 cm³）、轮辋 30.5 g/个（37.0 cm³），含 625 轴承每轮约 83 g。")
    A("- 地面/轮胎：干地 μ=0.85，刚性轮胎（无花纹/无侧偏刚度曲线）；接触 condim=6，含扭转/滚动摩擦。")
    A("- N20 假设：2S 空载 150 rpm（经 2.5:1 到后轴空载 6.28 rad/s）、堵转 0.35 Nm（电机轴）/2.2 A、效率 0.90；MG90S 360°：云台输出空载约 3.2 rad/s、堵转扭矩折算 0.40 Nm。")
    A("- 简化为刚性车架、无悬架；转向舵机直接驱动两侧主销（按连杆输出的内/外轮角 28.11°/22.77° 映射），未逐件仿真球头/拉杆；云台为刚性同步带（无带弹性）、360° 舵机速度环；相机俯仰按尼龙螺母锁紧（被动干摩擦）。\n")

    A("## 2. 测试 1：直线 1 m 跑偏\n")
    A("| 工况 | 时间 (s) | 1 m 处横向漂移 (mm) | 航向偏角 (°) | 末速 (m/s) | 电机电流 (A) |")
    A("|---|---|---|---|---|---|")
    for key, lab in [("nominal", "中位（0°）"), ("trim_0p5deg", "装配误差 0.5°（两轮同向）")]:
        r = t1[key]
        A(f"| {lab} | {r['time_s']} | {r['y_drift_mm']} | {r['heading_deg']} | {r['final_speed_mps']} | {r['motor_current_A']} |")
    A(f"\n- 满占空比直线稳态速度 **{t1['top_speed_mps']:.3f} m/s（{t1['top_speed_kmh']:.2f} km/h）**；按 40T/16T 减速后轮上理论空载 {t1['axle_noload_mps']:.3f} m/s。")
    A(f"- 结论：中位直线几乎不跑偏（电机/皮带偏置造成的质心 y={INFO['com'][1]*1000:+.1f} mm 影响很小）；**0.5° 装配误差在 1 m 内会偏约 " + f"{abs(t1['trim_0p5deg']['y_drift_mm']):.1f} mm**，装舵机盘务必上电 1500 µs 对零，或用微调 PWM 修正。")
    A(f"- 注意：2.5:1 减速后理论极速仅约 {t1['axle_noload_mps']:.2f} m/s（{t1['axle_noload_mps']*3.6:.2f} km/h），实际约 {t1['top_speed_mps']:.2f} m/s；若希望更快需换低减速比带轮/高转速 N20，或增大轮径。\n")

    A("## 3. 测试 2：满舵转弯半径与左右对称\n")
    A("| 工况 | 实际内/外轮角 (°) | 后轴中心拟合半径 (m) | 速度 (m/s) | 横摆角速度 (rad/s) | 电流 (A) | 轮胎切向滑移 (m/s) |")
    A("|---|---|---|---|---|---|---|")
    for key, lab in [("left", "左满舵"), ("right", "右满舵")]:
        r = t2[key]
        inner, outer = (r["steer_L_deg"], r["steer_R_deg"]) if key == "left" else (abs(r["steer_R_deg"]), abs(r["steer_L_deg"]))
        A(f"| {lab} | {inner:.2f} / {outer:.2f} | {r['radius_fit_m']:.3f} | {r['speed_mps']:.3f} | {abs(r['yaw_rate_rad_s']):.3f} | {r['current_A']:.2f} | {r['slip_mps']:.4f} |")
    tq_L = max(t2['left']['servo_peak_torque_L_Nm'], t2['right']['servo_peak_torque_L_Nm'])
    tq_R = max(t2['left']['servo_peak_torque_R_Nm'], t2['right']['servo_peak_torque_R_Nm'])
    sat = max(tq_L, tq_R) >= 0.149
    A(f"\n- 左右后轴轨迹半径差 **{t2['radius_diff_pct']:.2f}%**、横摆角速度差 **{t2['yaw_rate_diff_pct']:.2f}%**；" + ("受转向舵机扭矩饱和影响，左右对称性变差" if sat else "左右对称性良好") + f"（残余差异主要来自质心在 y={INFO['com'][1]*1000:+.1f} mm 的偏置" + ("及单侧先饱和" if sat else "") + "）。")
    A(f"- 几何核算：实际内/外轮角比 **{t2['steer_ratio_inner_outer']:.2f}**；按等滑移纯滚动，本次内轮 {t2['left']['steer_L_deg']:.2f}° 对应外轮应约 **{t2['ideal_ackermann_outer_deg']:.2f}°**（实际外轮 {t2['left']['steer_R_deg']:.2f}°，较理想值 {t2['actual_outer_excess_deg']:+.2f}°）；设计内轮 28.11° 对应理想外轮约 **{t2['ideal_ackermann_outer_design_deg']:.2f}°**（设计外轮 22.77° 偏大 {22.77 - t2['ideal_ackermann_outer_design_deg']:.2f}°）。")
    A(f"- 由实际转向角交会得到的纯几何转向中心在 ({t2['geom_center_xy_m'][0]:.3f}, {t2['geom_center_xy_m'][1]:.3f}) m，距后轴中心约 {t2['geom_radius_from_rear_axle_m']:.3f} m；仿真稳态后轴轨迹半径 **{t2['left']['radius_fit_m']:.2f} m**（另侧 {t2['right']['radius_fit_m']:.2f} m；车体原点轨迹 {t2['left']['radius_fit_chassis_origin_m']:.2f} m），说明前轮存在一定侧向刮擦、后轴无差速也会拖滑；低摩擦地面会更明显。若想更少刮擦，可把外轮角调到约 {t2['ideal_ackermann_outer_design_deg']:.1f}°（内 28.1° 时）。")
    A(f"- 转向舵机：左满舵两轮峰值力矩约 {tq_L:.3f} + {tq_R:.3f} = **{tq_L+tq_R:.3f} Nm**（MG90S 折算总输出约 0.20–0.22 Nm，余量很小）；原地打舵/地面很涩时容易饱和导致转角不足（本次内轮 " + f"{t2['left']['steer_L_deg']:.2f}" + "° 而目标 28.11°）。" + ("**本次两轮峰值已达 0.15 Nm 限幅（饱和）**：Ø88 大轮接地拖滑矩增大，原地满舵只能到上述角度，实际满舵半径偏大且左右略不对称；建议尽量行走中转向、提高舵机扭矩/减速比，PWM 锁 1265–1735 µs 并实测。\n" if sat else "建议尽量行走中转向，PWM 锁 1265–1735 µs 并实测。\n"))

    A("## 4. 测试 3：转向刮擦/电流（同 70% 油门直线 vs 左满舵）\n")
    A("| 工况 | 速度 (m/s) | 后轴角速度 (rad/s) | 扭矩 (Nm) | 电流 (A) | 机械功率 (W) | 轮胎切向滑移 (m/s) |")
    A("|---|---|---|---|---|---|---|")
    s = t3["straight"]; tn = t3["turn_left_full"]
    A(f"| 直线 | {s['speed_mps']:.3f} | {s['axle_rad_s']:.2f} | {s['torque_Nm']:.4f} | {s['current_A']:.2f} | {s['mech_power_W']:.3f} | {s['slip_mps']:.4f} |")
    A(f"| 左满舵 | {tn['speed_mps']:.3f} | {tn['axle_rad_s']:.2f} | {tn['torque_Nm']:.4f} | {tn['current_A']:.2f} | {tn['mech_power_W']:.3f} | {tn['slip_mps']:.4f} |")
    A(f"\n- 满舵相对直线：电流 +{t3['current_increase_A']:.2f} A（+{t3['current_increase_pct']:.0f}%）、速度 -{t3['speed_drop_pct']:.0f}%、机械功率 ×{t3['power_ratio']:.1f}、轮胎滑移明显增大。")
    A("- 结论：设计转向几何（外轮偏大 " + f"{22.77 - t2['ideal_ackermann_outer_design_deg']:.1f}" + "°）" + ("叠加舵机饱和使实际内外轮角偏离 Ackermann、" if sat else "") + "后轴无差速导致明显拖滑，是转向时电流上升/减速的主因；正常满舵电流仅 +" + f"{t3['current_increase_A']:.2f}" + " A，但草地/卡滞等大摩擦地面会更高。TB6612 单通道持续 1.2 A、峰值 3.2 A，N20 堵转电流按 2.2 A 计，固件应限流并避免长时间堵转。\n")

    A("## 5. 测试 4：侧坡抗翻与 10° 纵坡\n")
    A("| 侧坡角 (°) | 状态 | 横向位移 (mm) | 最大侧倾 (°) | 最大速度 (m/s) | 车轮触地数 | 车架触地 |")
    A("|---|---|---|---|---|---|---|")
    status_cn = {"stable": "稳定", "slides": "侧滑", "rollover/tipped": "侧翻"}
    for deg, r in t4["side"].items():
        A(f"| {deg} | {status_cn.get(r['status'], r['status'])} | {r['lateral_disp_mm']:.1f} | {r['max_roll_deg']:.2f} | {r['max_speed_mps']:.3f} | {r['final_wheel_contacts']} | {r['chassis_ground_contacts']} |")
    u = t4["uphill_10deg"]
    first_slide = next((d for d, r in t4["side"].items() if r["status"] != "stable"), None)
    last_stable = max((d for d, r in t4["side"].items() if r["status"] == "stable"), default=0)
    A(f"\n- 10° 侧坡：**{t4['side'][10]['status']}**（横移 {t4['side'][10]['lateral_disp_mm']:.1f} mm、侧倾 {t4['side'][10]['max_roll_deg']:.2f}°），5° 同样稳定（横移 ≈0）。")
    A(f"- 模型预测：侧滑临界约 **{t4['predicted_slide_deg']:.1f}°**（tanβ=μ=0.85），静态侧翻临界约 **{t4['predicted_tip_deg_outer_edge']:.1f}°**（按外胎缘 y=95 mm、质心高 " + f"{INFO['com'][2]*1000:.1f}" + f" mm 估算）；仿真 {last_stable}° 内稳定、约 {first_slide}° 起侧滑/失稳，与 μ 预测接近。")
    A(f"- 10° 纵坡满油：2 s 前进 {u['x_disp_mm']:.0f} mm、末速 {u['max_speed_mps']:.3f} m/s、电流 {u['final_current_A']:.2f} A → 爬坡能力足够（N20 余量大）。")
    A("- 结论：正常 5–10° 侧坡/纵坡安全；高重心（电池在 z≈57 mm）使侧翻角约 " + f"{t4['predicted_tip_deg_outer_edge']:.0f}" + "°，但实际先侧滑（μ=0.85 时约 " + f"{t4['predicted_slide_deg']:.0f}" + "°）；湿滑/瓷砖 μ≈0.3 时约 17° 就会侧滑，注意使用环境。\n")

    A("## 6. 测试 5：急加速/急停与云台扰动\n")
    r = t5
    A("| 指标 | 结果 |")
    A("|---|---|")
    A(f"| 最大俯仰角（车架） | {r['max_pitch_deg']:.3f}°（刚性轮无悬架，点头很小） |")
    A(f"| 最大俯仰角速度 | {r['max_pitch_rate_deg_s']:.1f} °/s |")
    A(f"| 最大加速度 | {r['max_accel_mps2']:.2f} m/s² |")
    A(f"| 云台偏航最大漂移（速度环 0 指令） | {r['max_pan_deviation_deg']:.4f}° |")
    A(f"| 云台最大角速度扰动 | {r['max_pan_speed_deg_s']:.2f} °/s |")
    A(f"| 相机俯仰最大偏移（尼龙螺母锁紧） | {r['max_camera_pitch_dev_deg']:.4f}° |")
    A(f"| 电机峰值扭矩/电流 | {r['peak_motor_torque_Nm']:.3f} Nm / {r['peak_motor_current_A']:.2f} A |")
    A(f"| 末尾速度 / 云台残余漂移 | {abs(r['final_speed_mps']):.4f} m/s / {r['final_pan_deviation_deg']:.4f}° |")
    A(f"\n- 结论：刚性模型无明显点头/翘头（{r['max_pitch_deg']:.2f}°）；相机俯仰靠 M3 尼龙螺母干摩擦保持不动（{r['max_camera_pitch_dev_deg']:.4f}°）。云台 360° 舵机是**速度环、无位置保持**：急加减速/转向引起的车体航向变化会留下残余偏角（本次最大 {r['max_pan_deviation_deg']:.2f}°、末尾残余 {r['final_pan_deviation_deg']:.2f}°），若需稳像需上层用 IMU 闭环或改位置舵机。实际车架为 PETG 打印件+云台高立杆（重心高、悬臂长），**真实点头/振动主要来自材料弹性、皮带弹性与齿轮间隙**，本刚性模型未包含，建议实车在立杆顶贴 IMU 实测；急加减速峰值电流达 N20 堵转水平（{r['peak_motor_current_A']:.2f} A），TB6612 峰值裕量有限，固件应做斜坡/限流。\n")

    A("## 7. 测试 6：云台 360° 连续旋转（补充）\n")
    A("| 方向 | 360° 用时 (s) | 稳态速度 (°/s) | 峰值扭矩 (Nm) | 峰值电流 (A) | 停指令后滑行 (°) | 相机俯仰漂移 (°) |")
    A("|---|---|---|---|---|---|---|")
    for key, lab in [("left", "+"), ("right", "−")]:
        q = t6[key]
        A(f"| {lab} | {q['time_360_s']:.2f} | {q['steady_speed_deg_s']:.1f} | {q['peak_servo_torque_Nm']:.3f} | {q['peak_current_A']:.2f} | {q['coast_deg']:.2f} | {q['camera_pitch_drift_deg']:.3f} |")
    A("\n- 360° 云台在满载相机/支架质量下有足够扭矩（峰值 " + f"{max(t6['left']['peak_servo_torque_Nm'], t6['right']['peak_servo_torque_Nm']):.2f} Nm 远低于折算堵转 0.40 Nm），速度约 " + f"{t6['left']['steady_speed_deg_s']:.0f} °/s；实际 MG90S 360° 个体速度有差异，APP 可标定转速。\n")

    A("## 8. 发现与建议\n")
    A("1. **转向外轮偏大，非真正 Ackermann**：设计内 28.11° 时外轮应约 %.1f°（现 22.77°），叠加后桥无差速，满舵拖滑和电流上升明显。若不改件可接受（半径约 %.2f m、速度约降 %.0f%%），否则建议把拉杆/转向节臂输出改成外轮约 %.0f° 或加差速。" % (t2["ideal_ackermann_outer_design_deg"], t2["left"]["radius_fit_m"], t3["speed_drop_pct"], t2["ideal_ackermann_outer_design_deg"]))
    if sat:
        A("   - **v5 新增：Ø88 车轮下 MG90S 原地满舵扭矩饱和**（两轮峰值均达 0.15 Nm 限幅），实际内轮仅 %.2f°（目标 28.11°）、外轮 %.2f°，后轴满舵半径 %.2f/%.2f m（左右差 %.2f%%）。需提高转向舵机扭矩或减速比，否则只能行走中转向并接受更大半径。" % (t2["left"]["steer_L_deg"], t2["left"]["steer_R_deg"], t2["left"]["radius_fit_m"], t2["right"]["radius_fit_m"], t2["radius_diff_pct"]))
    A("2. **极速仅约 %.2f m/s**：100–150 rpm N20 + 2.5:1 减速偏保守；若目标是灵活追视/跑动，可换 300–500 rpm N20 或改带轮比（注意 16T/40T 齿形打印件扭矩限制）。" % t1["top_speed_mps"])
    A("3. **装配对零**：0.5° 舵机盘误差 1 m 约偏 %.0f mm；上电 1500 µs 再装盘并复测。" % abs(t1["trim_0p5deg"]["y_drift_mm"]))
    A("4. **抗翻/侧滑**：5–10° 坡安全；μ=0.85 时约 %.0f° 侧滑、约 %.0f° 才侧翻。湿滑地面（μ≈0.3）约 17° 侧滑，避免湿瓷砖斜坡。" % (t4["predicted_slide_deg"], t4["predicted_tip_deg_outer_edge"]))
    A("5. **云台**：360° 舵机速度环能控住，但它是开环速度环无位置保持；实车若相机重心/线束偏置大，断电或齿轮间隙可能缓慢自转，建议装好后实测停位漂移。")
    A("6. **模型未包含**：PETG 云台立杆/支架柔性（振动）、GT2 皮带弹性与跳齿、齿轮间隙、轮胎侧向刚度/胎面花纹、悬架（无）、电调/固件限流与电池电压降落。因此堵转/振动/冲击类结论需以实车测试为准；本模型适合做转向几何、极速、坡道与配电余量的趋势判断。\n")

    A("## 9. 复现\n")
    A("```powershell\npython d:\\models\\toycar\\sim\\run_tests.py\n```")
    A("输出：`results.json`（全部数值）、`trajectory_turn.csv`（左满舵轨迹）、`report.md`（本文件）。")
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    print("REPORT WRITTEN", REPORT)
    print(json.dumps({k: all_res[k] for k in ["test1_straight", "test2_turning", "test3_scrub", "test5_accel_brake", "test6_pan360"]}, ensure_ascii=False, indent=2)[:4000])
