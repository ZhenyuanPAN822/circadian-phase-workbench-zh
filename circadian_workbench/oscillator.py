"""Kronauer L+P circadian oscillator forward simulation.

Reference: Forger, D. B., Jewett, M. E., and Kronauer, R. E. (1999). A simpler model
of the human circadian pacemaker. J Biol Rhythms, 14, 532-537.

Simplified L+P form integrated by RK4 fixed-step.
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta


# Coefficients from Forger Jewett Kronauer 1999 (simplified L+P)
TAU_X = 24.2
GAMMA = 0.13
Q_COEF = 1.0 / 3.0
K_COEF = 0.55
ALPHA0 = 0.05
BETA = 0.0075
P_LIGHT = 0.5
B_COEF = 0.0
G_COEF = 19.875
I0 = 9500.0  # reference lux


def alpha_of_I(intensity_lux):
    if intensity_lux <= 0:
        return 0.0
    return ALPHA0 * (intensity_lux / I0) ** P_LIGHT


def derivatives(state, intensity_lux):
    x, xc, n = state
    a = alpha_of_I(intensity_lux)
    drive = G_COEF * a * (1 - n)
    B = drive * (1 - B_COEF * x) * (1 - B_COEF * xc)
    dx_dt = (math.pi / 12.0) * (xc + GAMMA * (x / 3.0 + (4.0 / 3.0) * x ** 3 - (256.0 / 105.0) * x ** 7) + B)
    omega = 2 * math.pi / TAU_X
    dxc_dt = (math.pi / 12.0) * (Q_COEF * B * xc - ((24.0 / (0.99729 * TAU_X)) ** 2 + K_COEF * B) * x)
    dn_dt = 60.0 * (a * (1 - n) - BETA * n)
    return (dx_dt, dxc_dt, dn_dt)


def rk4_step(state, intensity_lux, dt):
    k1 = derivatives(state, intensity_lux)
    s2 = tuple(state[i] + dt / 2 * k1[i] for i in range(3))
    k2 = derivatives(s2, intensity_lux)
    s3 = tuple(state[i] + dt / 2 * k2[i] for i in range(3))
    k3 = derivatives(s3, intensity_lux)
    s4 = tuple(state[i] + dt * k3[i] for i in range(3))
    k4 = derivatives(s4, intensity_lux)
    return tuple(state[i] + dt / 6 * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(3))


def initial_state_from_dlmo(dlmo_hours):
    """Map DLMO hour to oscillator phase angle. DLMO conventionally at phase ~ -2.5 (pi-related)."""
    angle = (dlmo_hours / 24.0) * 2 * math.pi
    x0 = math.cos(angle - math.pi)
    xc0 = math.sin(angle - math.pi)
    return (x0, xc0, 0.5)


def integrate(initial_state, light_function, total_hours, dt=0.05):
    """Forward integrate from t=0 to t=total_hours using RK4.

    light_function: callable t (hours) -> lux intensity
    Returns (final_state, stable_flag, trajectory_xs).
    """
    state = initial_state
    t = 0.0
    steps = int(total_hours / dt)
    stable = True
    trajectory = []
    for _ in range(steps):
        intensity = light_function(t)
        state = rk4_step(state, intensity, dt)
        x, xc, n = state
        if abs(x) > 5.0 or abs(xc) > 5.0:
            stable = False
            state = (max(-5.0, min(5.0, x)), max(-5.0, min(5.0, xc)), max(0.0, min(1.0, n)))
        trajectory.append(state[0])
        t += dt
    return state, stable, trajectory


def predicted_dlmo_from_state(state):
    """Recover predicted DLMO hour from oscillator state (inverse of initial_state_from_dlmo)."""
    x, xc, _ = state
    angle = math.atan2(xc, x) + math.pi
    if angle < 0:
        angle += 2 * math.pi
    if angle >= 2 * math.pi:
        angle -= 2 * math.pi
    dlmo = (angle / (2 * math.pi)) * 24.0
    return dlmo % 24.0


def light_function_from_blocks(light_blocks, start_date, bright_lux=8000.0, avoid_lux=10.0, ambient_lux=200.0):
    """Build a callable t (hours since start) -> lux."""
    base = datetime.strptime(start_date, "%Y-%m-%d")
    block_table = []
    for lb in light_blocks:
        d = datetime.strptime(lb.date, "%Y-%m-%d")
        day_offset_hours = (d - base).total_seconds() / 3600.0
        for (start, end) in lb.bright_blocks:
            block_table.append((day_offset_hours + _hhmm_to_hours(start),
                                day_offset_hours + _hhmm_to_hours(end),
                                bright_lux))
        for (start, end) in lb.avoid_blocks:
            block_table.append((day_offset_hours + _hhmm_to_hours(start),
                                day_offset_hours + _hhmm_to_hours(end),
                                avoid_lux))

    def light_at(t):
        for (s, e, lux) in block_table:
            if s <= t < e:
                return lux
        return ambient_lux

    return light_at


def _hhmm_to_hours(s):
    return int(s[:2]) + int(s[3:]) / 60.0
