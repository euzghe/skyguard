import pytest

from benchmark.conditions import STRATEGIES
from benchmark.strategies import (
    ALL,
    FenceState,
    PX4Builtin,
    StaticBuffer,
    StoppingDistance,
    WindAware,
)


def test_codes_match_condition_table():
    assert tuple(s.code for s in ALL) == STRATEGIES


def test_px4_builtin_never_brakes_offboard():
    assert not PX4Builtin().must_brake(FenceState(margin_m=0.1, outward_speed_mps=14))


@pytest.mark.parametrize("strategy", ALL[1:])
def test_no_brake_when_moving_away(strategy):
    assert not strategy.must_brake(FenceState(margin_m=0.5, outward_speed_mps=-3))


def test_static_buffer_ignores_speed():
    s = StaticBuffer(buffer_m=10)
    assert s.must_brake(FenceState(margin_m=9, outward_speed_mps=1))
    assert not s.must_brake(FenceState(margin_m=11, outward_speed_mps=14))


def test_stopping_distance_grows_with_speed():
    s = StoppingDistance(reaction_s=0.5, decel_mps2=2.5)
    # 10 m/s: 10*0.5 + 100/5 = 25 m
    assert s.required_margin(FenceState(0, 10)) == pytest.approx(25.0)
    assert s.must_brake(FenceState(margin_m=24, outward_speed_mps=10))
    assert not s.must_brake(FenceState(margin_m=26, outward_speed_mps=10))


def test_wind_aware_adds_outward_drift_only():
    m2, m3 = StoppingDistance(), WindAware()
    calm = FenceState(0, 10, outward_wind_mps=0)
    out = FenceState(0, 10, outward_wind_mps=6)
    inward = FenceState(0, 10, outward_wind_mps=-6)
    assert m3.required_margin(calm) == pytest.approx(m2.required_margin(calm))
    # 6 m/s * (0.5 s + 10/2.5 s) = 27 m extra
    assert m3.required_margin(out) == pytest.approx(m2.required_margin(out) + 27.0)
    assert m3.required_margin(inward) == pytest.approx(m2.required_margin(inward))
