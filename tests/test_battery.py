import pytest

from battery import ReturnModel, drain_rate


def test_needs_at_least_two_samples():
    assert drain_rate([(0, 90)]) is None


def test_constant_drain_is_measured_exactly():
    samples = [(t, 90 - 0.5 * t) for t in range(10)]  # saniyede %0.5
    assert drain_rate(samples) == pytest.approx(0.5)


def test_noise_is_averaged_out():
    samples = [(0, 90.0), (1, 89.7), (2, 88.9), (3, 88.6), (4, 87.9)]
    assert drain_rate(samples) == pytest.approx(0.52, abs=0.05)


def test_charging_battery_counts_as_zero_drain():
    assert drain_rate([(0, 50), (10, 60)]) == 0


MODEL = ReturnModel(cruise_speed_m_s=5, descent_speed_m_s=1, overhead_s=15, reserve_pct=10)


def test_time_to_home():
    # 100 m / 5 m/s = 20 s, 20 m / 1 m/s = 20 s, + 15 s pay
    assert MODEL.time_to_home_s(100, 20) == pytest.approx(55)


def test_far_drone_must_return_earlier_than_near_drone():
    rate = 0.5  # %/s
    # Aynı şarj (%40): yakındaki drone devam edebilir, uzaktaki dönmeli
    assert not MODEL.must_return(40, distance_m=10, altitude_m=20, rate_pct_s=rate)
    assert MODEL.must_return(40, distance_m=200, altitude_m=20, rate_pct_s=rate)


def test_threshold_moves_with_distance():
    rate = 0.5
    near = MODEL.return_cost_pct(10, 20, rate) + MODEL.reserve_pct
    far = MODEL.return_cost_pct(200, 20, rate) + MODEL.reserve_pct
    assert far > near
