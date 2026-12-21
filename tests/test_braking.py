import pytest

from geofence import outward_speed, stopping_distance


def test_stationary_drone_needs_no_distance():
    assert stopping_distance(0) == 0


def test_braking_distance_grows_with_square_of_speed():
    # tepki süresini sıfırlayıp sadece frenleme yoluna bakalım
    slow = stopping_distance(5, reaction_s=0)
    fast = stopping_distance(10, reaction_s=0)
    assert fast == pytest.approx(4 * slow)


def test_known_value():
    # 12 m/s: 0.5 s tepki = 6 m, frenleme = 144 / 5 = 28.8 m
    assert stopping_distance(12) == pytest.approx(34.8)


def test_flying_straight_out_counts_fully():
    assert outward_speed(50, 0, 10, 0) == pytest.approx(10)


def test_flying_home_is_negative():
    assert outward_speed(50, 0, -10, 0) == pytest.approx(-10)


def test_flying_along_the_fence_is_not_outward():
    assert outward_speed(50, 0, 0, 10) == pytest.approx(0)


def test_diagonal_takes_only_the_outward_component():
    assert outward_speed(0, 50, 6, 8) == pytest.approx(8)
