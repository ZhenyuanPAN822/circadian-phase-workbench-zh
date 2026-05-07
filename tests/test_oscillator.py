"""Tests for Kronauer oscillator."""

from __future__ import annotations

from circadian_workbench.oscillator import (
    initial_state_from_dlmo,
    integrate,
    predicted_dlmo_from_state,
    light_function_from_blocks,
    rk4_step,
    derivatives,
)
from circadian_workbench.models import LightBlock


def test_initial_state_returns_3_tuple():
    s = initial_state_from_dlmo(22.0)
    assert len(s) == 3


def test_constant_dim_light_yields_finite_state():
    initial = initial_state_from_dlmo(22.0)
    light_fn = lambda t: 50.0  # dim ambient
    final, stable, _ = integrate(initial, light_fn, total_hours=24, dt=0.1)
    assert all(abs(v) < 5 for v in final)
    assert stable


def test_bright_pulses_change_phase():
    initial = initial_state_from_dlmo(22.0)
    blocks = (LightBlock(date="2026-01-01", bright_blocks=(("08:00", "10:00"),)),)
    light_fn = light_function_from_blocks(blocks, "2026-01-01")
    final, stable, _ = integrate(initial, light_fn, total_hours=24, dt=0.1)
    initial_phase = predicted_dlmo_from_state(initial)
    final_phase = predicted_dlmo_from_state(final)
    # Phases differ (oscillator advances or delays)
    assert abs(initial_phase - final_phase) > 0.01


def test_predicted_dlmo_from_state_round_trip():
    initial = initial_state_from_dlmo(20.0)
    recovered = predicted_dlmo_from_state(initial)
    assert abs(recovered - 20.0) < 1.0 or abs((recovered - 20.0) % 24) < 1.0
