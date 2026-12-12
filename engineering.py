"""Conceptual Afridev-style hydraulics and actuator dynamics, in SI units."""
from dataclasses import dataclass, replace

import numpy as np
from scipy.integrate import cumulative_trapezoid
from scipy.signal import detrend, find_peaks, sosfiltfilt, butter, spectrogram, welch
from scipy.stats import kurtosis, skew

RHO = 1000.0
GRAVITY = 9.81


@dataclass(frozen=True)
class Pump:
    head: float = 15
    stroke: float = .18
    cpm: float = 30
    bore: float = .05
    pipe_id: float = .052
    pipe_length: float = 17
    roughness: float = .0000015
    minor_k: float = 4
    volumetric: float = .8
    seal: float = 1
    foot_valve: float = 1
    friction_n: float = 35
    lever: float = 3
    rod_arm: float = .18


SCENARIOS = {
    "Reference": {},
    "Piston seal degradation": {"seal": .55},
    "Foot valve leakage": {"foot_valve": .7},
    "Increased mechanical friction": {"friction_n": 135},
    "Lower groundwater": {"head": 25, "pipe_length": 27},
    "Reduced pumping efficiency": {"volumetric": .5},
    "Restricted flow": {"pipe_id": .026, "minor_k": 12},
    "Connecting rod wear": {"stroke": .15, "friction_n": 65},
    "Increased operating force": {"lever": 2, "friction_n": 95},
}


def hydraulics(pump):
    p = pump
    values = vars(p)
    if (not all(np.isfinite(list(values.values()))) or not 0 < p.stroke <= .225
            or min(p.bore, p.pipe_id, p.lever, p.rod_arm) <= 0 or p.stroke >= 2 * p.rod_arm
            or min(p.head, p.cpm, p.pipe_length, p.roughness, p.minor_k, p.friction_n) < 0
            or not all(0 <= value <= 1 for value in (p.volumetric, p.seal, p.foot_valve))):
        raise ValueError("Invalid pump inputs. Check positive dimensions and efficiency fractions.")
    area = np.pi * p.bore**2 / 4
    swept = area * p.stroke
    swept_rate = swept * p.cpm / 60
    delivered = swept_rate * p.volumetric * p.seal * p.foot_valve
    pipe_area = np.pi * p.pipe_id**2 / 4
    delivery_velocity = 2 * delivered / pipe_area  # flow during the delivery half-cycle
    reynolds = delivery_velocity * p.pipe_id / 1e-6
    if reynolds == 0:
        factor = 0
    else:
        laminar = 64 / reynolds
        turbulent = .25 / np.log10(p.roughness / (3.7 * p.pipe_id) + 5.74 / reynolds**.9)**2
        blend = np.clip((reynolds - 2300) / 1700, 0, 1)
        factor = (1 - blend) * laminar + blend * turbulent
    friction_head = factor * p.pipe_length / p.pipe_id * delivery_velocity**2 / (2 * GRAVITY)
    minor_head = p.minor_k * delivery_velocity**2 / (2 * GRAVITY)
    total_head = p.head + friction_head + minor_head
    pressure = RHO * GRAVITY * total_head
    hydraulic_force = pressure * area
    return {
        "flow_lpm": delivered * 60000, "swept_volume_l": swept * 1000,
        "estimated_slip_lpm": (swept_rate - delivered) * 60000,
        "pipe_reynolds": reynolds, "static_head_m": p.head, "pipe_friction_head_m": friction_head,
        "minor_loss_head_m": minor_head, "dynamic_head_m": total_head,
        "pressure_kpa": pressure / 1000, "piston_force_n": hydraulic_force,
        "handle_force_n": (hydraulic_force + p.friction_n) / p.lever,
        "hydraulic_power_w": RHO * GRAVITY * p.head * delivered,
        "estimated_input_w": pressure * swept_rate + 2 * p.friction_n * p.stroke * p.cpm / 60,
    }


def stroke_cycle(pump, samples=181):
    hydraulics(pump)
    phase = np.linspace(0, 2 * np.pi, samples)
    omega = 2 * np.pi * pump.cpm / 60
    amplitude = pump.stroke / 2
    displacement = -amplitude * np.cos(phase)
    return {
        "cycle": phase / (2 * np.pi), "rod_m": displacement,
        "velocity_m_s": amplitude * omega * np.sin(phase),
        "acceleration_m_s2": amplitude * omega**2 * np.cos(phase),
        "handle_degrees": np.degrees(np.arcsin(displacement / pump.rod_arm)),
        "foot_valve_open": phase < np.pi, "piston_valve_open": phase >= np.pi,
    }


def scenario_comparison():
    return [{
        "scenario": name, **hydraulics(replace(Pump(), **changes))
    } for name, changes in SCENARIOS.items()]


def control_experiment(kp=.035, ki=.07, kd=.002, setpoint=25, disturbance=5,
                       limit=1, windup_gain=5, duration=20, dt=.01):
    """First-order speed plant: dx/dt = (-x + 55u - disturbance)/0.85."""
    if (not all(np.isfinite([kp, ki, kd, setpoint, disturbance, limit, windup_gain, duration, dt]))
            or min(kp, ki, kd, windup_gain, setpoint, disturbance) < 0
            or not 0 < dt <= .05 or not 0 < limit <= 1 or duration < 10):
        raise ValueError("Controller inputs are outside the laboratory bounds.")
    gain, tau, derivative_tau = 55., .85, .08
    time = np.arange(0, duration + dt / 2, dt)
    demand = np.where(time >= 1, setpoint, 0)
    load = np.where(time >= duration / 2, disturbance, 0)
    closed, opened, command, open_command = (np.zeros_like(time) for _ in range(4))
    integral = estimate = 0.
    decay = np.exp(-dt / tau)
    for i in range(len(time) - 1):
        error = demand[i] - closed[i]
        derivative = (closed[i] - estimate) / derivative_tau
        estimate += dt * derivative
        requested = kp * error + integral - kd * derivative
        command[i] = np.clip(requested, 0, limit)
        if ki:
            integral += dt * (ki * error + windup_gain * (command[i] - requested))
        open_command[i] = np.clip(demand[i] / gain, 0, limit)
        closed[i + 1] = decay * closed[i] + (1 - decay) * (gain * command[i] - load[i])
        opened[i + 1] = decay * opened[i] + (1 - decay) * (gain * open_command[i] - load[i])
    command[-1], open_command[-1] = command[-2], open_command[-2]
    matrix = np.array([
        [(-1 - gain * (kp + kd / derivative_tau)) / tau, gain / tau,
         gain * kd / (tau * derivative_tau)],
        [-ki, 0, 0],
        [1 / derivative_tau, 0, -1 / derivative_tau],
    ])
    poles = np.linalg.eigvals(matrix if ki else matrix[np.ix_([0, 2], [0, 2])])
    energy = lambda duty: cumulative_trapezoid(100 * duty, time, initial=0) / 3600
    return {"time": time, "reference": demand, "open_cpm": opened, "closed_cpm": closed,
            "closed_duty": command, "open_duty": open_command, "disturbance": load,
            "open_wh": energy(open_command), "closed_wh": energy(command), "poles": poles,
            "locally_stable": bool(np.all(poles.real < 0))}


def rate_options(pump, community_flow_lpm):
    rows = [{"cycles_per_min": speed, **hydraulics(replace(pump, cpm=speed))}
            for speed in range(5, 56)]
    for row in rows:
        row["joules_per_litre"] = 60 * row["estimated_input_w"] / row["flow_lpm"] if row["flow_lpm"] else np.inf
    feasible = [row for row in rows if row["flow_lpm"] >= community_flow_lpm and row["flow_lpm"] > 0]
    return rows, min(feasible, key=lambda row: row["joules_per_litre"]) if feasible else None


def sampling_rate(seconds, tolerance=.02):
    seconds = np.asarray(seconds, dtype=float)
    steps = np.diff(seconds)
    if seconds.ndim != 1 or len(steps) < 31 or not np.isfinite(steps).all():
        raise ValueError("At least 32 finite timestamps are required.")
    step = np.median(steps)
    if step <= 0 or (steps <= 0).any() or (abs(steps - step) > tolerance * step).any():
        raise ValueError("Sampling has gaps, duplicate timestamps or more than 2% jitter.")
    return float(1 / step)


def signal_analysis(values, fs, band=None, cycle_band=None):
    from twin import spectral_features

    raw = np.asarray(values, dtype=float)
    spectral_features(raw, fs)  # validate the input sample window
    values = detrend(raw, type="constant")
    if band:
        low, high = band
        if not 0 < low < high < fs / 2:
            raise ValueError("Band-pass cutoffs must be ordered and below Nyquist.")
        values = sosfiltfilt(butter(4, band, btype="bandpass", fs=fs, output="sos"), values)
    statistics, hz, amplitude = spectral_features(values, fs)
    statistics["raw_mean"] = float(raw.mean())
    statistics["skewness"] = float(skew(values, bias=False)) if statistics["rms"] else None
    statistics["excess_kurtosis"] = float(kurtosis(values, bias=False)) if statistics["rms"] else None
    segment = min(len(values), 256)
    psd_hz, psd = welch(values, fs, nperseg=segment)
    frequencies, times, power = spectrogram(values, fs, nperseg=segment)
    peaks = np.array([], dtype=int)
    if cycle_band and statistics["rms"]:
        low, high = cycle_band
        if not 0 < low < high < fs / 2:
            raise ValueError("Cycle frequency range must be ordered and below Nyquist.")
        filtered = sosfiltfilt(butter(2, cycle_band, btype="bandpass", fs=fs, output="sos"), values)
        peaks, _ = find_peaks(filtered, distance=max(1, int(fs / high)),
                              prominence=np.std(filtered))
    return {"statistics": statistics, "hz": hz, "amplitude": amplitude, "signal": values,
            "psd_hz": psd_hz, "psd": psd, "spectrogram_hz": frequencies,
            "spectrogram_time": times, "spectrogram_power": power, "peaks": peaks}
